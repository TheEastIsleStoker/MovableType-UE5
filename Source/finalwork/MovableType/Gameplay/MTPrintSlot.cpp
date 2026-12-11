#include "MovableType/Gameplay/MTPrintSlot.h"
#include "MovableType/Gameplay/MTTypeBlock.h"
#include "MovableType/Gameplay/MTMechanismBase.h"
#include "MovableType/Player/MTInteractionComponent.h"
#include "MovableType/Core/MTGameMode.h"
#include "MovableType/UI/MTWorldLabelWidget.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "UObject/ConstructorHelpers.h"

AMTPrintSlot::AMTPrintSlot()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	DeskMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DeskMesh"));
	SetRootComponent(DeskMesh);
	DeskMesh->SetRelativeScale3D(FVector(1.05f, 1.05f, 0.9f));
	DeskMesh->SetCollisionProfileName(TEXT("BlockAll"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeFinder.Succeeded())
	{
		DeskMesh->SetStaticMesh(CubeFinder.Object);
	}

	PaperMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PaperMesh"));
	PaperMesh->SetupAttachment(DeskMesh);
	PaperMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 52.0f));
	PaperMesh->SetRelativeScale3D(FVector(0.76f, 0.76f, 0.05f));
	PaperMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeFinder.Succeeded())
	{
		PaperMesh->SetStaticMesh(CubeFinder.Object);
	}

	BlockSnapPoint = CreateDefaultSubobject<USceneComponent>(TEXT("BlockSnapPoint"));
	BlockSnapPoint->SetupAttachment(DeskMesh);
	BlockSnapPoint->SetRelativeLocation(FVector(0.0f, 0.0f, 68.0f));

	SlotHintWidgetComp = CreateDefaultSubobject<UWidgetComponent>(TEXT("SlotHintWidgetComp"));
	SlotHintWidgetComp->SetupAttachment(DeskMesh);
	SlotHintWidgetComp->SetWidgetSpace(EWidgetSpace::World);
	SlotHintWidgetComp->SetDrawSize(FVector2D(220.0f, 68.0f));
	SlotHintWidgetComp->SetRelativeLocation(FVector(0.0f, 0.0f, 118.0f));
	SlotHintWidgetComp->SetRelativeScale3D(FVector(0.55f, 0.55f, 0.55f));
	SlotHintWidgetComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SlotHintWidgetComp->SetTwoSided(true);

	SlotDisplayName = FText::FromString(TEXT("宣纸印台"));
}

void AMTPrintSlot::BeginPlay()
{
	Super::BeginPlay();

	if (PaperMesh->GetNumMaterials() > 0)
	{
		PaperMID = PaperMesh->CreateAndSetMaterialInstanceDynamic(0);
	}

	BuildHintWidget();
}

void AMTPrintSlot::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!bPlayingStampAnim || !IsValid(CurrentBlock))
	{
		bPlayingStampAnim = false;
		SetActorTickEnabled(false);
		return;
	}

	StampAnimTime += DeltaTime;
	const float T = FMath::Clamp(StampAnimTime / FMath::Max(StampAnimDuration, 0.01f), 0.0f, 1.0f);
	// Crisp downward seal press (ease-in drop + subtle rebound settle)
	const float EaseT = FMath::InterpEaseIn(0.0f, 1.0f, T, 2.5f);
	const float ZOffset = FMath::Lerp(16.0f, 0.0f, EaseT);
	CurrentBlock->SetActorLocationAndRotation(StampTargetLoc + FVector(0.0f, 0.0f, ZOffset), StampTargetRot, false, nullptr, ETeleportType::TeleportPhysics);

	if (T >= 1.0f)
	{
		bPlayingStampAnim = false;
		SetActorTickEnabled(false);
	}
}

void AMTPrintSlot::BuildHintWidget()
{
	if (!SlotHintWidgetComp)
	{
		return;
	}

	SlotHintWidgetComp->SetWidgetClass(UMTWorldLabelWidget::StaticClass());
	SlotHintWidgetComp->InitWidget();

	if (UMTWorldLabelWidget* HintWidget = Cast<UMTWorldLabelWidget>(SlotHintWidgetComp->GetUserWidgetObject()))
	{
		FString LabelText = SlotDisplayName.ToString();
		if (AllowedCharTypes.Num() > 0)
		{
			LabelText = FString::Printf(TEXT("%s · %s"), *LabelText, *BuildAllowedCharsSummary());
		}

		HintWidget->ConfigureLabel(
			FText::FromString(LabelText),
			FLinearColor(0.95f, 0.91f, 0.84f, 1.0f),
			FLinearColor(0.09f, 0.09f, 0.08f, 0.78f),
			22);
	}
}

FString AMTPrintSlot::BuildAllowedCharsSummary() const
{
	FString Summary;
	for (int32 i = 0; i < AllowedCharTypes.Num(); ++i)
	{
		if (i > 0)
		{
			Summary += TEXT("/");
		}
		Summary += FString::Printf(TEXT("【%s】"), *MTCharMeta::GetGlyphString(AllowedCharTypes[i]));
	}
	return Summary;
}

bool AMTPrintSlot::CanAcceptChar(EMTCharType CharType) const
{
	if (CharType == EMTCharType::None)
	{
		return false;
	}
	if (AllowedCharTypes.Num() == 0)
	{
		return true;
	}
	return AllowedCharTypes.Contains(CharType);
}

bool AMTPrintSlot::CanInteract_Implementation(AActor* Interactor) const
{
	return Interactor != nullptr;
}

FText AMTPrintSlot::GetInteractPrompt_Implementation(AActor* Interactor) const
{
	const UMTInteractionComponent* InteractComp = Interactor ? Interactor->FindComponentByClass<UMTInteractionComponent>() : nullptr;
	const AMTTypeBlock* HeldBlock = InteractComp ? InteractComp->GetHeldBlock() : nullptr;

	if (!CurrentBlock)
	{
		if (!HeldBlock)
		{
			if (AllowedCharTypes.Num() > 0)
			{
				return FText::FromString(FString::Printf(TEXT("%s（请手持 %s 落印）"), *SlotDisplayName.ToString(), *BuildAllowedCharsSummary()));
			}
			return FText::FromString(FString::Printf(TEXT("%s（请先拾取活字）"), *SlotDisplayName.ToString()));
		}

		if (!CanAcceptChar(HeldBlock->GetCharType()))
		{
			return FText::FromString(FString::Printf(TEXT("此印台需落印 %s"), *BuildAllowedCharsSummary()));
		}

		return FText::FromString(FString::Printf(TEXT("按 [E] 落印【%s】"), *MTCharMeta::GetGlyphString(HeldBlock->GetCharType())));
	}

	if (!HeldBlock)
	{
		return FText::FromString(FString::Printf(TEXT("按 [E] 取回活字【%s】"), *MTCharMeta::GetGlyphString(CurrentBlock->GetCharType())));
	}

	if (!CanAcceptChar(HeldBlock->GetCharType()))
	{
		return FText::FromString(FString::Printf(TEXT("无法替换：此印台需 %s"), *BuildAllowedCharsSummary()));
	}

	return FText::FromString(FString::Printf(TEXT("按 [E] 以【%s】替换【%s】"),
		*MTCharMeta::GetGlyphString(HeldBlock->GetCharType()),
		*MTCharMeta::GetGlyphString(CurrentBlock->GetCharType())));
}

void AMTPrintSlot::OnInteract_Implementation(AActor* Interactor)
{
	if (!Interactor)
	{
		return;
	}

	UMTInteractionComponent* InteractComp = Interactor->FindComponentByClass<UMTInteractionComponent>();
	if (!InteractComp)
	{
		return;
	}

	AMTTypeBlock* HeldBlock = InteractComp->GetHeldBlock();

	// Case 1: Empty slot + player holding block -> Stamp
	if (!CurrentBlock)
	{
		if (!HeldBlock)
		{
			if (AMTGameMode* GM = GetWorld()->GetAuthGameMode<AMTGameMode>())
			{
				GM->BroadcastToast(FText::FromString(TEXT("请先拾取活字块，再于印台落印")));
			}
			return;
		}

		if (!CanAcceptChar(HeldBlock->GetCharType()))
		{
			if (AMTGameMode* GM = GetWorld()->GetAuthGameMode<AMTGameMode>())
			{
				GM->BroadcastToast(FText::FromString(FString::Printf(TEXT("此印台仅可落印 %s"), *BuildAllowedCharsSummary())));
			}
			return;
		}

		AMTTypeBlock* Released = InteractComp->ReleaseHeldBlock();
		if (Released)
		{
			PlaceBlockInternal(Released);
		}
		return;
	}

	// Case 2: Occupied slot + player empty-handed -> Pick up
	if (!HeldBlock)
	{
		AMTTypeBlock* Removed = RemoveBlockInternal(true);
		if (Removed)
		{
			InteractComp->HoldBlock(Removed);
		}
		return;
	}

	// Case 3: Occupied slot + player holding another block -> Swap
	if (!CanAcceptChar(HeldBlock->GetCharType()))
	{
		if (AMTGameMode* GM = GetWorld()->GetAuthGameMode<AMTGameMode>())
		{
			GM->BroadcastToast(FText::FromString(FString::Printf(TEXT("此印台仅可落印 %s"), *BuildAllowedCharsSummary())));
		}
		return;
	}

	AMTTypeBlock* NewBlock = InteractComp->ReleaseHeldBlock();
	AMTTypeBlock* OldBlock = RemoveBlockInternal(true);
	if (NewBlock)
	{
		PlaceBlockInternal(NewBlock);
	}
	if (OldBlock)
	{
		InteractComp->HoldBlock(OldBlock);
	}
}

void AMTPrintSlot::SetHighlighted_Implementation(bool bHighlight)
{
	if (DeskMesh)
	{
		DeskMesh->SetRenderCustomDepth(bHighlight);
	}
	if (PaperMID)
	{
		PaperMID->SetScalarParameterValue(TEXT("HighlightIntensity"), bHighlight ? 1.0f : 0.0f);
	}
}

void AMTPrintSlot::PlaceBlockInternal(AMTTypeBlock* Block)
{
	if (!Block)
	{
		return;
	}

	CurrentBlock = Block;
	Block->SetSlottedState(true, this);

	const FVector SnapLocation = BlockSnapPoint ? BlockSnapPoint->GetComponentLocation() : (GetActorLocation() + FVector(0.0f, 0.0f, 68.0f));
	const FRotator SnapRotation = BlockSnapPoint ? BlockSnapPoint->GetComponentRotation() : GetActorRotation();
	StampTargetLoc = SnapLocation;
	StampTargetRot = SnapRotation;
	StampAnimTime = 0.0f;
	bPlayingStampAnim = true;
	SetActorTickEnabled(true);
	Block->SetActorLocationAndRotation(SnapLocation + FVector(0.0f, 0.0f, 16.0f), SnapRotation, false, nullptr, ETeleportType::TeleportPhysics);

	if (PaperMID)
	{
		PaperMID->SetScalarParameterValue(TEXT("InkActive"), 1.0f);
		PaperMID->SetVectorParameterValue(TEXT("InkColor"), MTCharMeta::GetAccentColor(Block->GetCharType()));
	}

	if (StampVFX)
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, StampVFX, SnapLocation, SnapRotation);
	}
	if (StampSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, StampSound, SnapLocation);
	}

	NotifyMechanisms(true, Block->GetCharType());
	OnSlotChanged.Broadcast(this, Block, true);
}

AMTTypeBlock* AMTPrintSlot::RemoveBlockInternal(bool bNotifyMechanisms)
{
	AMTTypeBlock* Removed = CurrentBlock.Get();
	if (!Removed)
	{
		return nullptr;
	}

	const EMTCharType RemovedChar = Removed->GetCharType();
	bPlayingStampAnim = false;
	SetActorTickEnabled(false);
	CurrentBlock = nullptr;
	Removed->SetSlottedState(false, nullptr);

	if (PaperMID)
	{
		PaperMID->SetScalarParameterValue(TEXT("InkActive"), 0.0f);
	}

	if (RemoveSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, RemoveSound, GetActorLocation());
	}

	if (bNotifyMechanisms)
	{
		NotifyMechanisms(false, RemovedChar);
	}

	OnSlotChanged.Broadcast(this, Removed, false);
	return Removed;
}

void AMTPrintSlot::ClearSlot(bool bNotifyMechanisms)
{
	RemoveBlockInternal(bNotifyMechanisms);
}

void AMTPrintSlot::NotifyMechanisms(bool bActive, EMTCharType SourceChar)
{
	for (TObjectPtr<AMTMechanismBase>& Mech : LinkedMechanisms)
	{
		if (IsValid(Mech))
		{
			Mech->SetActivated(bActive, SourceChar);
		}
	}
}
