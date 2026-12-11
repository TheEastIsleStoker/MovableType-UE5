#include "MovableType/Gameplay/MTRoomZone.h"
#include "MovableType/Gameplay/MTTypeBlock.h"
#include "MovableType/Player/MTCharacter.h"
#include "MovableType/Core/MTGameMode.h"
#include "Components/BoxComponent.h"

AMTRoomZone::AMTRoomZone()
{
	PrimaryActorTick.bCanEverTick = false;

	ZoneBox = CreateDefaultSubobject<UBoxComponent>(TEXT("ZoneBox"));
	SetRootComponent(ZoneBox);
	ZoneBox->SetBoxExtent(FVector(250.0f, 250.0f, 150.0f));
	ZoneBox->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	ZoneBox->SetGenerateOverlapEvents(true);

	RespawnPoint = CreateDefaultSubobject<USceneComponent>(TEXT("RespawnPoint"));
	RespawnPoint->SetupAttachment(ZoneBox);
	RespawnPoint->SetRelativeLocation(FVector(0.0f, 0.0f, 20.0f));
}

void AMTRoomZone::BeginPlay()
{
	Super::BeginPlay();
	ZoneBox->OnComponentBeginOverlap.AddDynamic(this, &AMTRoomZone::HandleBeginOverlap);
}

void AMTRoomZone::HandleBeginOverlap(UPrimitiveComponent* OverlappedComp, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	if (!OtherActor)
	{
		return;
	}

	AMTGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<AMTGameMode>() : nullptr;

	if (bIsKillZone)
	{
		if (AMTTypeBlock* Block = Cast<AMTTypeBlock>(OtherActor))
		{
			Block->ResetToHome();
			if (GM)
			{
				GM->BroadcastToast(FText::FromString(TEXT("活字已自动归位")));
			}
			return;
		}

		if (Cast<AMTCharacter>(OtherActor) && GM)
		{
			GM->RespawnPlayer();
			GM->BroadcastToast(FText::FromString(TEXT("跌落水池，已回到本室起点")));
		}
		return;
	}

	if (Cast<AMTCharacter>(OtherActor) && GM)
	{
		const FTransform SafeTransform = RespawnPoint ? RespawnPoint->GetComponentTransform() : GetActorTransform();
		GM->SetCurrentRoom(RoomIndex, SafeTransform);
	}
}
