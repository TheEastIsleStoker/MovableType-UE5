#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "MovableType/Core/MTGameplayTypes.h"
#include "MTGameMode.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FMTOnFlowStateChanged, EMTGameFlowState, NewState);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FMTOnRoomChanged, int32, NewRoomIndex);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FMTOnToastMessage, const FText&, Message);

UCLASS(Blueprintable)
class FINALWORK_API AMTGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AMTGameMode();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	UFUNCTION(BlueprintCallable, Category = "MovableType|Flow")
	void StartGame();

	UFUNCTION(BlueprintCallable, Category = "MovableType|Flow")
	void TogglePause();

	UFUNCTION(BlueprintCallable, Category = "MovableType|Flow")
	void RestartGame();

	UFUNCTION(BlueprintCallable, Category = "MovableType|Flow")
	void TriggerVictory();

	UFUNCTION(BlueprintCallable, Category = "MovableType|Room")
	void SetCurrentRoom(int32 NewRoomIndex, const FTransform& SafeRespawnTransform);

	UFUNCTION(BlueprintCallable, Category = "MovableType|Room")
	void ResetCurrentRoomBlocks();

	UFUNCTION(BlueprintCallable, Category = "MovableType|Room")
	void RespawnPlayer();

	UFUNCTION(BlueprintCallable, Category = "MovableType|UI")
	void BroadcastToast(const FText& Message);

	UFUNCTION(BlueprintPure, Category = "MovableType|Flow")
	EMTGameFlowState GetFlowState() const { return FlowState; }

	UFUNCTION(BlueprintPure, Category = "MovableType|Room")
	int32 GetCurrentRoomIndex() const { return CurrentRoomIndex; }

	UFUNCTION(BlueprintPure, Category = "MovableType|Flow")
	float GetElapsedPlaySeconds() const { return ElapsedPlaySeconds; }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Flow")
	bool bStartInMainMenu = true;

	UPROPERTY(BlueprintAssignable, Category = "MovableType|Flow")
	FMTOnFlowStateChanged OnFlowStateChanged;

	UPROPERTY(BlueprintAssignable, Category = "MovableType|Room")
	FMTOnRoomChanged OnRoomChanged;

	UPROPERTY(BlueprintAssignable, Category = "MovableType|UI")
	FMTOnToastMessage OnToastMessage;

protected:
	void SetFlowState(EMTGameFlowState NewState);

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Flow")
	EMTGameFlowState FlowState = EMTGameFlowState::MainMenu;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Room")
	int32 CurrentRoomIndex = 1;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Flow")
	float ElapsedPlaySeconds = 0.0f;

	FTransform InitialStartTransform;
	FTransform CurrentRespawnTransform;
	bool bHasRespawnTransform = false;
};
