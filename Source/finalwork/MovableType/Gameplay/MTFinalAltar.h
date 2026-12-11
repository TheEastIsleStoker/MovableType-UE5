#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MTFinalAltar.generated.h"

class UStaticMeshComponent;
class AMTPrintSlot;
class AMTTypeBlock;
class UNiagaraSystem;
class USoundBase;

UCLASS(Blueprintable)
class FINALWORK_API AMTFinalAltar : public AActor
{
	GENERATED_BODY()

public:
	AMTFinalAltar();

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Altar")
	TObjectPtr<UStaticMeshComponent> AltarMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Altar")
	TArray<TObjectPtr<AMTPrintSlot>> RequiredSlots;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Altar")
	TArray<TObjectPtr<AActor>> VictoryVisualActors;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|FX")
	TObjectPtr<UNiagaraSystem> VictoryVFX;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Audio")
	TObjectPtr<USoundBase> VictorySound;

	UFUNCTION(BlueprintCallable, Category = "MovableType|Altar")
	void ResetAltar();

protected:
	UFUNCTION()
	void HandleSlotChanged(AMTPrintSlot* Slot, AMTTypeBlock* Block, bool bPlaced);

	void CheckCompletion();

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Altar")
	bool bVictoryTriggered = false;
};
