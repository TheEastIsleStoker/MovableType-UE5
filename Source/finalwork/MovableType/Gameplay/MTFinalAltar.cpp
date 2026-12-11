#include "MovableType/Gameplay/MTFinalAltar.h"
#include "MovableType/Gameplay/MTPrintSlot.h"
#include "MovableType/Gameplay/MTTypeBlock.h"
#include "MovableType/Core/MTGameMode.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "UObject/ConstructorHelpers.h"

AMTFinalAltar::AMTFinalAltar()
{
	PrimaryActorTick.bCanEverTick = false;

	AltarMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AltarMesh"));
	SetRootComponent(AltarMesh);
	AltarMesh->SetRelativeScale3D(FVector(3.2f, 1.8f, 0.7f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeFinder.Succeeded())
	{
		AltarMesh->SetStaticMesh(CubeFinder.Object);
	}
}

void AMTFinalAltar::BeginPlay()
{
	Super::BeginPlay();

	for (TObjectPtr<AMTPrintSlot>& Slot : RequiredSlots)
	{
		if (IsValid(Slot))
		{
			Slot->OnSlotChanged.AddUniqueDynamic(this, &AMTFinalAltar::HandleSlotChanged);
		}
	}
}

void AMTFinalAltar::ResetAltar()
{
	bVictoryTriggered = false;
	for (TObjectPtr<AActor>& VisActor : VictoryVisualActors)
	{
		if (IsValid(VisActor))
		{
			VisActor->SetActorHiddenInGame(true);
		}
	}
}

void AMTFinalAltar::HandleSlotChanged(AMTPrintSlot* Slot, AMTTypeBlock* Block, bool bPlaced)
{
	if (bPlaced)
	{
		CheckCompletion();
	}
}

void AMTFinalAltar::CheckCompletion()
{
	if (bVictoryTriggered || RequiredSlots.Num() == 0)
	{
		return;
	}

	int32 FilledCount = 0;
	for (const TObjectPtr<AMTPrintSlot>& Slot : RequiredSlots)
	{
		if (!IsValid(Slot) || Slot->GetCurrentBlock() == nullptr)
		{
			continue;
		}
		++FilledCount;
	}

	if (FilledCount < RequiredSlots.Num())
	{
		if (AMTGameMode* GM = GetWorld()->GetAuthGameMode<AMTGameMode>())
		{
			GM->BroadcastToast(FText::FromString(FString::Printf(TEXT("总坛排版进度：%d / %d"), FilledCount, RequiredSlots.Num())));
		}
		return;
	}

	bVictoryTriggered = true;

	if (VictoryVFX)
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, VictoryVFX, GetActorLocation() + FVector(0.0f, 0.0f, 100.0f), GetActorRotation());
	}
	if (VictorySound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, VictorySound, GetActorLocation());
	}

	for (TObjectPtr<AActor>& VisActor : VictoryVisualActors)
	{
		if (IsValid(VisActor))
		{
			VisActor->SetActorHiddenInGame(false);
		}
	}

	if (AMTGameMode* GM = GetWorld()->GetAuthGameMode<AMTGameMode>())
	{
		GM->TriggerVictory();
	}
}
