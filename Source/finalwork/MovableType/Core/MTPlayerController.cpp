#include "MovableType/Core/MTPlayerController.h"
#include "MovableType/Core/MTGameMode.h"
#include "MovableType/Player/MTCharacter.h"
#include "MovableType/Player/MTInteractionComponent.h"
#include "MovableType/UI/MTHUDWidget.h"
#include "MovableType/UI/MTMenuWidget.h"
#include "Engine/World.h"

AMTPlayerController::AMTPlayerController()
{
	HUDWidgetClass = UMTHUDWidget::StaticClass();
	MenuWidgetClass = UMTMenuWidget::StaticClass();
}

void AMTPlayerController::BeginPlay()
{
	Super::BeginPlay();

	EnsureWidgetsCreated();
	BindPawnToHUD(GetPawn());

	if (AMTGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<AMTGameMode>() : nullptr)
	{
		GM->OnFlowStateChanged.AddDynamic(this, &AMTPlayerController::HandleFlowStateChanged);
		if (HUDWidget)
		{
			HUDWidget->BindToGameMode(GM);
		}
		if (MenuWidget)
		{
			MenuWidget->BindToGameMode(GM);
		}
		HandleFlowStateChanged(GM->GetFlowState());
	}
}

void AMTPlayerController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	EnsureWidgetsCreated();
	BindPawnToHUD(InPawn);
}

void AMTPlayerController::EnsureWidgetsCreated()
{
	if (!IsLocalController())
	{
		return;
	}

	if (!HUDWidget)
	{
		TSubclassOf<UMTHUDWidget> ClassToUse = HUDWidgetClass ? HUDWidgetClass : TSubclassOf<UMTHUDWidget>(UMTHUDWidget::StaticClass());
		HUDWidget = CreateWidget<UMTHUDWidget>(this, ClassToUse);
		if (HUDWidget)
		{
			HUDWidget->AddToViewport(10);
		}
	}

	if (!MenuWidget)
	{
		TSubclassOf<UMTMenuWidget> ClassToUse = MenuWidgetClass ? MenuWidgetClass : TSubclassOf<UMTMenuWidget>(UMTMenuWidget::StaticClass());
		MenuWidget = CreateWidget<UMTMenuWidget>(this, ClassToUse);
		if (MenuWidget)
		{
			MenuWidget->AddToViewport(50);
		}
	}
}

void AMTPlayerController::BindPawnToHUD(APawn* InPawn)
{
	if (!HUDWidget || !InPawn)
	{
		return;
	}

	if (UMTInteractionComponent* InteractComp = InPawn->FindComponentByClass<UMTInteractionComponent>())
	{
		HUDWidget->BindToInteractionComponent(InteractComp);
	}
}

void AMTPlayerController::HandleFlowStateChanged(EMTGameFlowState NewState)
{
	const bool bPlaying = (NewState == EMTGameFlowState::Playing);

	if (HUDWidget)
	{
		HUDWidget->SetVisibility(bPlaying ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed);
	}
	if (MenuWidget)
	{
		MenuWidget->ApplyFlowState(NewState);
	}

	SetPause(!bPlaying);
	bShowMouseCursor = !bPlaying;

	if (bPlaying)
	{
		FInputModeGameOnly GameModeInput;
		SetInputMode(GameModeInput);
	}
	else
	{
		FInputModeGameAndUI UIInput;
		UIInput.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		if (MenuWidget)
		{
			UIInput.SetWidgetToFocus(MenuWidget->TakeWidget());
		}
		SetInputMode(UIInput);
	}
}
