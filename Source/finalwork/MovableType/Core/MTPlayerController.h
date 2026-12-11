#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "MovableType/Core/MTGameplayTypes.h"
#include "MTPlayerController.generated.h"

class UMTHUDWidget;
class UMTMenuWidget;

UCLASS(Blueprintable)
class FINALWORK_API AMTPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AMTPlayerController();

	virtual void BeginPlay() override;
	virtual void OnPossess(APawn* InPawn) override;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|UI")
	TSubclassOf<UMTHUDWidget> HUDWidgetClass;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|UI")
	TSubclassOf<UMTMenuWidget> MenuWidgetClass;

protected:
	void EnsureWidgetsCreated();
	void BindPawnToHUD(APawn* InPawn);

	UFUNCTION()
	void HandleFlowStateChanged(EMTGameFlowState NewState);

	UPROPERTY(Transient)
	TObjectPtr<UMTHUDWidget> HUDWidget;

	UPROPERTY(Transient)
	TObjectPtr<UMTMenuWidget> MenuWidget;
};
