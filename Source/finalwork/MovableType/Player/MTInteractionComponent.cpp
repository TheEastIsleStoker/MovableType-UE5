#include "MovableType/Player/MTInteractionComponent.h"
#include "MovableType/Player/MTCharacter.h"
#include "MovableType/Gameplay/MTTypeBlock.h"
#include "MovableType/Core/IMTInteractable.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"

UMTInteractionComponent::UMTInteractionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UMTInteractionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	UpdateFocusTrace();
	UpdateHeldBlockTransform(DeltaTime);
}

void UMTInteractionComponent::UpdateFocusTrace()
{
	AMTCharacter* OwnerChar = Cast<AMTCharacter>(GetOwner());
	if (!OwnerChar || !OwnerChar->GetFirstPersonCamera())
	{
		SetFocusedActor(nullptr);
		return;
	}

	const FVector Start = OwnerChar->GetFirstPersonCamera()->GetComponentLocation();
	const FVector End = Start + OwnerChar->GetFirstPersonCamera()->GetForwardVector() * TraceDistance;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(MTInteractTrace), false);
	Params.AddIgnoredActor(OwnerChar);
	if (IsValid(HeldBlock))
	{
		Params.AddIgnoredActor(HeldBlock.Get());
	}

	FHitResult Hit;
	AActor* NewFocus = nullptr;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		AActor* HitActor = Hit.GetActor();
		if (IsValid(HitActor) && HitActor->GetClass()->ImplementsInterface(UMTInteractable::StaticClass()))
		{
			if (IMTInteractable::Execute_CanInteract(HitActor, OwnerChar))
			{
				NewFocus = HitActor;
			}
		}
	}

	SetFocusedActor(NewFocus);
	RefreshPromptNow();
}

void UMTInteractionComponent::SetFocusedActor(AActor* NewFocus)
{
	if (FocusedActor.Get() == NewFocus)
	{
		return;
	}

	if (IsValid(FocusedActor) && FocusedActor->GetClass()->ImplementsInterface(UMTInteractable::StaticClass()))
	{
		IMTInteractable::Execute_SetHighlighted(FocusedActor.Get(), false);
	}

	FocusedActor = NewFocus;

	if (IsValid(FocusedActor) && FocusedActor->GetClass()->ImplementsInterface(UMTInteractable::StaticClass()))
	{
		IMTInteractable::Execute_SetHighlighted(FocusedActor.Get(), true);
	}

	OnFocusStateChanged.Broadcast(IsValid(FocusedActor));
}

void UMTInteractionComponent::RefreshPromptNow()
{
	FText NewPrompt = FText::GetEmpty();
	if (IsValid(FocusedActor) && FocusedActor->GetClass()->ImplementsInterface(UMTInteractable::StaticClass()))
	{
		NewPrompt = IMTInteractable::Execute_GetInteractPrompt(FocusedActor.Get(), GetOwner());
	}

	if (!NewPrompt.EqualTo(LastBroadcastPrompt))
	{
		LastBroadcastPrompt = NewPrompt;
		OnPromptChanged.Broadcast(NewPrompt);
	}
}

void UMTInteractionComponent::TryInteract()
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const double Now = World->GetTimeSeconds();
	if (Now - LastInteractTimeSeconds < InteractCooldown)
	{
		return;
	}
	LastInteractTimeSeconds = Now;

	UpdateFocusTrace();

	if (IsValid(FocusedActor) && FocusedActor->GetClass()->ImplementsInterface(UMTInteractable::StaticClass()))
	{
		if (IMTInteractable::Execute_CanInteract(FocusedActor.Get(), GetOwner()))
		{
			IMTInteractable::Execute_OnInteract(FocusedActor.Get(), GetOwner());
			RefreshPromptNow();
		}
	}
}

bool UMTInteractionComponent::HoldBlock(AMTTypeBlock* Block)
{
	if (!IsValid(Block) || IsValid(HeldBlock) || Block->IsHeld() || Block->GetSlottedIn() != nullptr)
	{
		return false;
	}

	HeldBlock = Block;
	Block->SetHeldState(true, GetOwner());
	Block->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);

	if (FocusedActor.Get() == Block)
	{
		SetFocusedActor(nullptr);
	}

	OnHeldBlockChanged.Broadcast(HeldBlock.Get());
	RefreshPromptNow();
	return true;
}

AMTTypeBlock* UMTInteractionComponent::ReleaseHeldBlock()
{
	AMTTypeBlock* Released = HeldBlock.Get();
	if (!Released)
	{
		return nullptr;
	}

	HeldBlock = nullptr;
	Released->SetHeldState(false, nullptr);

	OnHeldBlockChanged.Broadcast(nullptr);
	RefreshPromptNow();
	return Released;
}

void UMTInteractionComponent::UpdateHeldBlockTransform(float DeltaTime)
{
	if (!IsValid(HeldBlock))
	{
		return;
	}

	AMTCharacter* OwnerChar = Cast<AMTCharacter>(GetOwner());
	if (!OwnerChar || !OwnerChar->GetHoldPoint())
	{
		return;
	}

	const float TimeSec = GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.0f;
	const FVector BobOffset(0.0f, FMath::Sin(TimeSec * 1.9f) * 0.8f, FMath::Sin(TimeSec * 3.1f) * 1.4f);
	const FVector TargetLoc = OwnerChar->GetHoldPoint()->GetComponentLocation() + BobOffset;
	const FRotator TargetRot = OwnerChar->GetHoldPoint()->GetComponentRotation() + FRotator(FMath::Sin(TimeSec * 2.2f) * 1.5f, 0.0f, 0.0f);

	const FVector CurrentLoc = HeldBlock->GetActorLocation();
	const FRotator CurrentRot = HeldBlock->GetActorRotation();

	const FVector NewLoc = FMath::VInterpTo(CurrentLoc, TargetLoc, DeltaTime, HoldInterpSpeed);
	const FRotator NewRot = FMath::RInterpTo(CurrentRot, TargetRot, DeltaTime, HoldInterpSpeed);

	HeldBlock->SetActorLocationAndRotation(NewLoc, NewRot, false, nullptr, ETeleportType::TeleportPhysics);
}
