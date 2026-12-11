#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "MovableType/Core/MTGameplayTypes.h"
#include "MTMenuWidget.generated.h"

class UTextBlock;
class UButton;
class AMTGameMode;

UCLASS(Blueprintable)
class FINALWORK_API UMTMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "MovableType|UI")
	void BindToGameMode(AMTGameMode* GameMode);

	UFUNCTION(BlueprintCallable, Category = "MovableType|UI")
	void ApplyFlowState(EMTGameFlowState NewState);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

	void BuildDefaultWidgetTree();
	UButton* CreateStyledButton(const FName& Name, const FString& Label, const FLinearColor& BgColor, UTextBlock*& OutLabel);

	UFUNCTION()
	void HandlePrimaryClicked();

	UFUNCTION()
	void HandleResetRoomClicked();

	UFUNCTION()
	void HandleRestartClicked();

	UFUNCTION()
	void HandleQuitClicked();

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> TitleText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> SubtitleText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> BodyText;

	UPROPERTY(Transient)
	TObjectPtr<UButton> PrimaryButton;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> PrimaryButtonLabel;

	UPROPERTY(Transient)
	TObjectPtr<UButton> ResetRoomButton;

	UPROPERTY(Transient)
	TObjectPtr<UButton> RestartButton;

	UPROPERTY(Transient)
	TObjectPtr<UButton> QuitButton;

	TWeakObjectPtr<AMTGameMode> BoundGameMode;
	EMTGameFlowState CurrentState = EMTGameFlowState::MainMenu;
};
