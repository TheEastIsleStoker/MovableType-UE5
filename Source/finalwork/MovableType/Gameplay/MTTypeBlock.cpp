#include "MovableType/Gameplay/MTTypeBlock.h"
#include "MovableType/Gameplay/MTPrintSlot.h"
#include "MovableType/Player/MTInteractionComponent.h"
#include "MovableType/UI/MTWorldLabelWidget.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AMTTypeBlock::AMTTypeBlock()
{
	PrimaryActorTick.bCanEverTick = false;

	BlockMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BlockMesh"));
	SetRootComponent(BlockMesh);
	BlockMesh->SetRelativeScale3D(FVector(0.42f, 0.42f, 0.26f));
	BlockMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeFinder.Succeeded())
	{
		BlockMesh->SetStaticMesh(CubeFinder.Object);
	}

	GlyphWidgetComp = CreateDefaultSubobject<UWidgetComponent>(TEXT("GlyphWidgetComp"));
	GlyphWidgetComp->SetupAttachment(BlockMesh);
	GlyphWidgetComp->SetWidgetSpace(EWidgetSpace::World);
	GlyphWidgetComp->SetDrawSize(FVector2D(140.0f, 140.0f));
	GlyphWidgetComp->SetRelativeLocation(FVector(0.0f, 0.0f, 52.0f));
	GlyphWidgetComp->SetRelativeRotation(FRotator(90.0f, 180.0f, 0.0f));
	GlyphWidgetComp->SetRelativeScale3D(FVector(0.65f, 0.65f, 0.65f));
	GlyphWidgetComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GlyphWidgetComp->SetTwoSided(true);
}

void AMTTypeBlock::BeginPlay()
{
	Super::BeginPlay();

	HomeTransform = GetActorTransform();

	if (BlockMesh->GetNumMaterials() > 0)
	{
		BlockMID = BlockMesh->CreateAndSetMaterialInstanceDynamic(0);
	}

	RefreshVisuals();
}

void AMTTypeBlock::BuildWorldGlyphWidget()
{
	if (!GlyphWidgetComp)
	{
		return;
	}

	const bool bShouldShow = bShowWorldGlyphWidget && (CustomGlyphTexture == nullptr);
	GlyphWidgetComp->SetVisibility(bShouldShow);
	if (!bShouldShow)
	{
		return;
	}

	GlyphWidgetComp->SetWidgetClass(UMTWorldLabelWidget::StaticClass());
	GlyphWidgetComp->InitWidget();

	if (UMTWorldLabelWidget* GlyphWidget = Cast<UMTWorldLabelWidget>(GlyphWidgetComp->GetUserWidgetObject()))
	{
		GlyphWidget->ConfigureLabel(
			FText::FromString(MTCharMeta::GetGlyphString(CharType)),
			MTCharMeta::GetAccentColor(CharType),
			FLinearColor(0.11f, 0.08f, 0.06f, 0.88f),
			64);
	}
}

void AMTTypeBlock::RefreshVisuals()
{
	if (BlockMID)
	{
		BlockMID->SetVectorParameterValue(TEXT("AccentColor"), MTCharMeta::GetAccentColor(CharType));
		if (CustomGlyphTexture)
		{
			BlockMID->SetTextureParameterValue(TEXT("GlyphTexture"), CustomGlyphTexture);
		}
	}

	BuildWorldGlyphWidget();
}

bool AMTTypeBlock::CanInteract_Implementation(AActor* Interactor) const
{
	return !bIsHeld && Interactor != nullptr;
}

FText AMTTypeBlock::GetInteractPrompt_Implementation(AActor* Interactor) const
{
	if (SlottedIn)
	{
		return IMTInteractable::Execute_GetInteractPrompt(SlottedIn.Get(), Interactor);
	}

	const UMTInteractionComponent* InteractComp = Interactor ? Interactor->FindComponentByClass<UMTInteractionComponent>() : nullptr;
	if (InteractComp && InteractComp->GetHeldBlock() != nullptr)
	{
		return FText::FromString(FString::Printf(TEXT("手中已有活字，先落印后再拾取【%s】"), *MTCharMeta::GetGlyphString(CharType)));
	}

	return FText::FromString(FString::Printf(TEXT("按 [E] 拾取活字【%s】"), *MTCharMeta::GetGlyphString(CharType)));
}

void AMTTypeBlock::OnInteract_Implementation(AActor* Interactor)
{
	if (!Interactor || bIsHeld)
	{
		return;
	}

	if (SlottedIn)
	{
		IMTInteractable::Execute_OnInteract(SlottedIn.Get(), Interactor);
		return;
	}

	if (UMTInteractionComponent* InteractComp = Interactor->FindComponentByClass<UMTInteractionComponent>())
	{
		if (InteractComp->GetHeldBlock() == nullptr)
		{
			InteractComp->HoldBlock(this);
		}
	}
}

void AMTTypeBlock::SetHighlighted_Implementation(bool bHighlight)
{
	if (BlockMesh)
	{
		BlockMesh->SetRenderCustomDepth(bHighlight);
	}
	if (BlockMID)
	{
		BlockMID->SetScalarParameterValue(TEXT("HighlightIntensity"), bHighlight ? 1.0f : 0.0f);
	}
}

void AMTTypeBlock::SetHeldState(bool bNewHeld, AActor* Holder)
{
	bIsHeld = bNewHeld;
	CurrentHolder = bNewHeld ? Holder : nullptr;

	if (bIsHeld)
	{
		const bool bWasSlotted = (SlottedIn != nullptr);
		SlottedIn = nullptr;
		BlockMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SetHighlighted_Implementation(false);
		if (!bWasSlotted && PickupSound)
		{
			UGameplayStatics::PlaySoundAtLocation(this, PickupSound, GetActorLocation());
		}
	}
	else
	{
		BlockMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	}
}

void AMTTypeBlock::SetSlottedState(bool bSlotted, AMTPrintSlot* InSlot)
{
	bIsHeld = false;
	CurrentHolder = nullptr;
	SlottedIn = bSlotted ? InSlot : nullptr;

	if (bSlotted)
	{
		BlockMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	}
	else
	{
		BlockMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	}
}

void AMTTypeBlock::ResetToHome()
{
	if (SlottedIn)
	{
		AMTPrintSlot* OldSlot = SlottedIn.Get();
		SlottedIn = nullptr;
		OldSlot->ClearSlot(true);
	}

	if (bIsHeld && CurrentHolder)
	{
		if (UMTInteractionComponent* InteractComp = CurrentHolder->FindComponentByClass<UMTInteractionComponent>())
		{
			if (InteractComp->GetHeldBlock() == this)
			{
				InteractComp->ReleaseHeldBlock();
			}
		}
	}

	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	bIsHeld = false;
	CurrentHolder = nullptr;
	SlottedIn = nullptr;
	SetActorTransform(HomeTransform, false, nullptr, ETeleportType::TeleportPhysics);
	BlockMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	SetHighlighted_Implementation(false);
}
