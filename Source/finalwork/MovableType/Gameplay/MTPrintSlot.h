#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MovableType/Core/IMTInteractable.h"
#include "MovableType/Core/MTGameplayTypes.h"
#include "MTPrintSlot.generated.h"

class UStaticMeshComponent;
class USceneComponent;
class UWidgetComponent;
class UMaterialInstanceDynamic;
class UNiagaraSystem;
class USoundBase;
class AMTTypeBlock;
class AMTMechanismBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FMTOnPrintSlotChanged, AMTPrintSlot*, Slot, AMTTypeBlock*, Block, bool, bPlaced);

UCLASS(Blueprintable)
class FINALWORK_API AMTPrintSlot : public AActor, public IMTInteractable
{
	GENERATED_BODY()

public:
	AMTPrintSlot();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	// IMTInteractable
	virtual bool CanInteract_Implementation(AActor* Interactor) const override;
	virtual FText GetInteractPrompt_Implementation(AActor* Interactor) const override;
	virtual void OnInteract_Implementation(AActor* Interactor) override;
	virtual void SetHighlighted_Implementation(bool bHighlight) override;

	UFUNCTION(BlueprintPure, Category = "MovableType|Slot")
	bool CanAcceptChar(EMTCharType CharType) const;

	UFUNCTION(BlueprintCallable, Category = "MovableType|Slot")
	void ClearSlot(bool bNotifyMechanisms = true);

	UFUNCTION(BlueprintPure, Category = "MovableType|Slot")
	AMTTypeBlock* GetCurrentBlock() const { return CurrentBlock.Get(); }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Slot")
	TObjectPtr<UStaticMeshComponent> DeskMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Slot")
	TObjectPtr<UStaticMeshComponent> PaperMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Slot")
	TObjectPtr<USceneComponent> BlockSnapPoint;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Slot")
	TObjectPtr<UWidgetComponent> SlotHintWidgetComp;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Slot")
	TArray<TObjectPtr<AMTMechanismBase>> LinkedMechanisms;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Slot")
	TArray<EMTCharType> AllowedCharTypes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Slot")
	FText SlotDisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|FX")
	TObjectPtr<UNiagaraSystem> StampVFX;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Audio")
	TObjectPtr<USoundBase> StampSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Audio")
	TObjectPtr<USoundBase> RemoveSound;

	UPROPERTY(BlueprintAssignable, Category = "MovableType|Slot")
	FMTOnPrintSlotChanged OnSlotChanged;

protected:
	void PlaceBlockInternal(AMTTypeBlock* Block);
	AMTTypeBlock* RemoveBlockInternal(bool bNotifyMechanisms);
	void NotifyMechanisms(bool bActive, EMTCharType SourceChar);
	void BuildHintWidget();
	FString BuildAllowedCharsSummary() const;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Slot")
	TObjectPtr<AMTTypeBlock> CurrentBlock;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> PaperMID;

	float StampAnimTime = 0.0f;
	float StampAnimDuration = 0.16f;
	bool bPlayingStampAnim = false;
	FVector StampTargetLoc = FVector::ZeroVector;
	FRotator StampTargetRot = FRotator::ZeroRotator;
};
