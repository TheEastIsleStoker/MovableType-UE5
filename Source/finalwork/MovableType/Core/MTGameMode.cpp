#include "MovableType/Core/MTGameMode.h"
#include "MovableType/Core/MTPlayerController.h"
#include "MovableType/Player/MTCharacter.h"
#include "MovableType/Player/MTInteractionComponent.h"
#include "MovableType/Gameplay/MTTypeBlock.h"
#include "MovableType/Gameplay/MTFinalAltar.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"

AMTGameMode::AMTGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = AMTCharacter::StaticClass();
	PlayerControllerClass = AMTPlayerController::StaticClass();
}

void AMTGameMode::BeginPlay()
{
	Super::BeginPlay();

	if (APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		InitialStartTransform = PlayerPawn->GetActorTransform();
		CurrentRespawnTransform = InitialStartTransform;
		bHasRespawnTransform = true;
	}

	SetFlowState(bStartInMainMenu ? EMTGameFlowState::MainMenu : EMTGameFlowState::Playing);
}

void AMTGameMode::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (FlowState == EMTGameFlowState::Playing)
	{
		ElapsedPlaySeconds += DeltaTime;
	}
}

void AMTGameMode::SetFlowState(EMTGameFlowState NewState)
{
	FlowState = NewState;
	OnFlowStateChanged.Broadcast(FlowState);
}

void AMTGameMode::StartGame()
{
	if (FlowState == EMTGameFlowState::MainMenu || FlowState == EMTGameFlowState::Paused)
	{
		SetFlowState(EMTGameFlowState::Playing);
	}
}

void AMTGameMode::TogglePause()
{
	if (FlowState == EMTGameFlowState::Playing)
	{
		SetFlowState(EMTGameFlowState::Paused);
	}
	else if (FlowState == EMTGameFlowState::Paused)
	{
		SetFlowState(EMTGameFlowState::Playing);
	}
}

void AMTGameMode::RestartGame()
{
	for (TActorIterator<AMTTypeBlock> It(GetWorld()); It; ++It)
	{
		if (IsValid(*It))
		{
			It->ResetToHome();
		}
	}

	for (TActorIterator<AMTFinalAltar> It(GetWorld()); It; ++It)
	{
		if (IsValid(*It))
		{
			It->ResetAltar();
		}
	}

	ElapsedPlaySeconds = 0.0f;
	CurrentRoomIndex = 1;
	CurrentRespawnTransform = InitialStartTransform;

	if (bHasRespawnTransform)
	{
		RespawnPlayer();
	}

	OnRoomChanged.Broadcast(CurrentRoomIndex);
	SetFlowState(EMTGameFlowState::Playing);
	BroadcastToast(FText::FromString(TEXT("已重新开始")));
}

void AMTGameMode::TriggerVictory()
{
	if (FlowState == EMTGameFlowState::Victory)
	{
		return;
	}
	SetFlowState(EMTGameFlowState::Victory);
}

void AMTGameMode::SetCurrentRoom(int32 NewRoomIndex, const FTransform& SafeRespawnTransform)
{
	if (!bHasRespawnTransform)
	{
		InitialStartTransform = SafeRespawnTransform;
	}
	CurrentRespawnTransform = SafeRespawnTransform;
	bHasRespawnTransform = true;

	if (CurrentRoomIndex != NewRoomIndex)
	{
		CurrentRoomIndex = NewRoomIndex;
		OnRoomChanged.Broadcast(CurrentRoomIndex);
		BroadcastToast(FText::FromString(FString::Printf(TEXT("已进入 %s"), *MTCharMeta::GetRoomTitle(CurrentRoomIndex).ToString())));
	}
}

void AMTGameMode::ResetCurrentRoomBlocks()
{
	int32 ResetCount = 0;

	// Also reset any block currently held by the player so cross-room carries cannot softlock
	if (APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		if (UMTInteractionComponent* InteractComp = PlayerPawn->FindComponentByClass<UMTInteractionComponent>())
		{
			if (AMTTypeBlock* Held = InteractComp->GetHeldBlock())
			{
				Held->ResetToHome();
				++ResetCount;
			}
		}
	}

	for (TActorIterator<AMTTypeBlock> It(GetWorld()); It; ++It)
	{
		if (IsValid(*It) && It->GetRoomIndex() == CurrentRoomIndex)
		{
			It->ResetToHome();
			++ResetCount;
		}
	}

	if (ResetCount > 0)
	{
		BroadcastToast(FText::FromString(TEXT("本室活字已全部归位")));
	}
	else
	{
		BroadcastToast(FText::FromString(TEXT("当前房间无可重置的活字")));
	}
}

void AMTGameMode::RespawnPlayer()
{
	if (!bHasRespawnTransform)
	{
		return;
	}

	if (ACharacter* PlayerChar = UGameplayStatics::GetPlayerCharacter(this, 0))
	{
		if (UCharacterMovementComponent* MoveComp = PlayerChar->GetCharacterMovement())
		{
			MoveComp->StopMovementImmediately();
		}
		PlayerChar->SetActorLocationAndRotation(
			CurrentRespawnTransform.GetLocation(),
			CurrentRespawnTransform.GetRotation().Rotator(),
			false,
			nullptr,
			ETeleportType::TeleportPhysics);

		if (APlayerController* PC = Cast<APlayerController>(PlayerChar->GetController()))
		{
			PC->SetControlRotation(CurrentRespawnTransform.GetRotation().Rotator());
		}
	}
}

void AMTGameMode::BroadcastToast(const FText& Message)
{
	OnToastMessage.Broadcast(Message);
}
