#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "MTHUDWidget.generated.h"

class UBorder;
class UTextBlock;
class AMTGameMode;
class AMTTypeBlock;
class UMTInteractionComponent;

UCLASS(Blueprintable)
class FINALWORK_API UMTHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "MovableType|UI")
	void BindToGameMode(AMTGameMode* GameMode);

	UFUNCTION(BlueprintCallable, Category = "MovableType|UI")
	void BindToInteractionComponent(UMTInteractionComponent* InteractionComp);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeDestruct() override;

	void BuildDefaultWidgetTree();

	UFUNCTION()
	void HandlePromptChanged(const FText& NewPrompt);

	UFUNCTION()
	void HandleHeldBlockChanged(AMTTypeBlock* NewHeldBlock);

	UFUNCTION()
	void HandleFocusStateChanged(bool bHasTarget);

	UFUNCTION()
	void HandleRoomChanged(int32 NewRoomIndex);

	UFUNCTION()
	void HandleToastMessage(const FText& Message);

	void HideToast();

	UPROPERTY(Transient)
	TObjectPtr<UBorder> CrosshairDot;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> PromptBorder;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> PromptText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> RoomTitleText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HeldBlockText;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> ToastBorder;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ToastText;

	TWeakObjectPtr<AMTGameMode> BoundGameMode;
	TWeakObjectPtr<UMTInteractionComponent> BoundInteractionComp;
	FTimerHandle ToastTimerHandle;
};
