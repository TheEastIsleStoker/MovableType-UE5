#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MovableType/Core/IMTInteractable.h"
#include "MovableType/Core/MTGameplayTypes.h"
#include "MTTypeBlock.generated.h"

class UStaticMeshComponent;
class UWidgetComponent;
class UMaterialInstanceDynamic;
class UTexture2D;
class USoundBase;
class AMTPrintSlot;

UCLASS(Blueprintable)
class FINALWORK_API AMTTypeBlock : public AActor, public IMTInteractable
{
	GENERATED_BODY()

public:
	AMTTypeBlock();

	virtual void BeginPlay() override;

	// IMTInteractable
	virtual bool CanInteract_Implementation(AActor* Interactor) const override;
	virtual FText GetInteractPrompt_Implementation(AActor* Interactor) const override;
	virtual void OnInteract_Implementation(AActor* Interactor) override;
	virtual void SetHighlighted_Implementation(bool bHighlight) override;

	UFUNCTION(BlueprintCallable, Category = "MovableType|Block")
	void RefreshVisuals();

	UFUNCTION(BlueprintCallable, Category = "MovableType|Block")
	void SetHeldState(bool bNewHeld, AActor* Holder = nullptr);

	UFUNCTION(BlueprintCallable, Category = "MovableType|Block")
	void SetSlottedState(bool bSlotted, AMTPrintSlot* InSlot);

	UFUNCTION(BlueprintCallable, Category = "MovableType|Block")
	void ResetToHome();

	UFUNCTION(BlueprintPure, Category = "MovableType|Block")
	EMTCharType GetCharType() const { return CharType; }

	UFUNCTION(BlueprintPure, Category = "MovableType|Block")
	int32 GetRoomIndex() const { return RoomIndex; }

	UFUNCTION(BlueprintPure, Category = "MovableType|Block")
	bool IsHeld() const { return bIsHeld; }

	UFUNCTION(BlueprintPure, Category = "MovableType|Block")
	AMTPrintSlot* GetSlottedIn() const { return SlottedIn.Get(); }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Block")
	TObjectPtr<UStaticMeshComponent> BlockMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Block")
	TObjectPtr<UWidgetComponent> GlyphWidgetComp;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Block")
	EMTCharType CharType = EMTCharType::Bridge;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Block")
	int32 RoomIndex = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Visual")
	TObjectPtr<UTexture2D> CustomGlyphTexture;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Visual")
	bool bShowWorldGlyphWidget = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Audio")
	TObjectPtr<USoundBase> PickupSound;

protected:
	void BuildWorldGlyphWidget();

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BlockMID;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Block")
	TObjectPtr<AMTPrintSlot> SlottedIn;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Block")
	TObjectPtr<AActor> CurrentHolder;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Block")
	bool bIsHeld = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Block")
	FTransform HomeTransform;
};
