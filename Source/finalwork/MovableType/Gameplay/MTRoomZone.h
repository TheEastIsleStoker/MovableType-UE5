#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MTRoomZone.generated.h"

class UBoxComponent;
class USceneComponent;

UCLASS(Blueprintable)
class FINALWORK_API AMTRoomZone : public AActor
{
	GENERATED_BODY()

public:
	AMTRoomZone();

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Zone")
	TObjectPtr<UBoxComponent> ZoneBox;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Zone")
	TObjectPtr<USceneComponent> RespawnPoint;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Zone")
	int32 RoomIndex = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Zone")
	bool bIsKillZone = false;

protected:
	UFUNCTION()
	void HandleBeginOverlap(UPrimitiveComponent* OverlappedComp, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
};
