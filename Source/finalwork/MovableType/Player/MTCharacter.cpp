#include "MovableType/Player/MTCharacter.h"
#include "MovableType/Player/MTInteractionComponent.h"
#include "MovableType/Core/MTGameMode.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

AMTCharacter::AMTCharacter()
{
	PrimaryActorTick.bCanEverTick = false;

	GetCapsuleComponent()->InitCapsuleSize(42.0f, 92.0f);

	FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
	FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
	FirstPersonCamera->SetRelativeLocation(FVector(0.0f, 0.0f, 64.0f));
	FirstPersonCamera->bUsePawnControlRotation = true;

	HoldPoint = CreateDefaultSubobject<USceneComponent>(TEXT("HoldPoint"));
	HoldPoint->SetupAttachment(FirstPersonCamera);
	HoldPoint->SetRelativeLocation(FVector(62.0f, 26.0f, -20.0f));
	HoldPoint->SetRelativeRotation(FRotator(-12.0f, -15.0f, 0.0f));

	InteractionComponent = CreateDefaultSubobject<UMTInteractionComponent>(TEXT("InteractionComponent"));

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->MaxWalkSpeed = 480.0f;
		MoveComp->JumpZVelocity = 460.0f;
		MoveComp->AirControl = 0.35f;
		MoveComp->MaxStepHeight = 45.0f;
		MoveComp->BrakingDecelerationWalking = 2400.0f;
	}
}

void AMTCharacter::BeginPlay()
{
	Super::BeginPlay();
	EnsureRuntimeInputAssets();
	RegisterMappingContext();
}

void AMTCharacter::PawnClientRestart()
{
	Super::PawnClientRestart();
	EnsureRuntimeInputAssets();
	RegisterMappingContext();
}

void AMTCharacter::EnsureRuntimeInputAssets()
{
	auto CreateRuntimeAction = [this](const TCHAR* Name, EInputActionValueType ValueType, bool bTriggerWhenPaused = false) -> UInputAction*
	{
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = ValueType;
		Action->bTriggerWhenPaused = bTriggerWhenPaused;
		RuntimeInputObjects.Add(Action);
		return Action;
	};

	if (!MoveAction)      { MoveAction = CreateRuntimeAction(TEXT("IA_MT_Move"), EInputActionValueType::Axis2D); }
	if (!LookAction)      { LookAction = CreateRuntimeAction(TEXT("IA_MT_Look"), EInputActionValueType::Axis2D); }
	if (!JumpAction)      { JumpAction = CreateRuntimeAction(TEXT("IA_MT_Jump"), EInputActionValueType::Boolean); }
	if (!InteractAction)  { InteractAction = CreateRuntimeAction(TEXT("IA_MT_Interact"), EInputActionValueType::Boolean); }
	if (!ResetRoomAction) { ResetRoomAction = CreateRuntimeAction(TEXT("IA_MT_ResetRoom"), EInputActionValueType::Boolean); }
	if (!PauseAction)     { PauseAction = CreateRuntimeAction(TEXT("IA_MT_Pause"), EInputActionValueType::Boolean, true); }
	else                  { PauseAction->bTriggerWhenPaused = true; }

	if (!DefaultMappingContext)
	{
		UInputMappingContext* Context = NewObject<UInputMappingContext>(this, TEXT("IMC_MT_Runtime"));
		RuntimeInputObjects.Add(Context);

		// W (+Y)
		{
			FEnhancedActionKeyMapping& MapW = Context->MapKey(MoveAction, EKeys::W);
			UInputModifierSwizzleAxis* Swizzle = NewObject<UInputModifierSwizzleAxis>(Context);
			Swizzle->Order = EInputAxisSwizzle::YXZ;
			MapW.Modifiers.Add(Swizzle);
		}
		// S (-Y)
		{
			FEnhancedActionKeyMapping& MapS = Context->MapKey(MoveAction, EKeys::S);
			UInputModifierSwizzleAxis* Swizzle = NewObject<UInputModifierSwizzleAxis>(Context);
			Swizzle->Order = EInputAxisSwizzle::YXZ;
			UInputModifierNegate* Negate = NewObject<UInputModifierNegate>(Context);
			MapS.Modifiers.Add(Swizzle);
			MapS.Modifiers.Add(Negate);
		}
		// D (+X)
		{
			Context->MapKey(MoveAction, EKeys::D);
		}
		// A (-X)
		{
			FEnhancedActionKeyMapping& MapA = Context->MapKey(MoveAction, EKeys::A);
			UInputModifierNegate* Negate = NewObject<UInputModifierNegate>(Context);
			MapA.Modifiers.Add(Negate);
		}
		// Mouse 2D (Negate Y so moving mouse up looks up)
		{
			FEnhancedActionKeyMapping& MapLook = Context->MapKey(LookAction, EKeys::Mouse2D);
			UInputModifierNegate* NegateY = NewObject<UInputModifierNegate>(Context);
			NegateY->bX = false;
			NegateY->bY = true;
			NegateY->bZ = false;
			MapLook.Modifiers.Add(NegateY);
		}

		Context->MapKey(JumpAction, EKeys::SpaceBar);
		Context->MapKey(InteractAction, EKeys::E);
		Context->MapKey(ResetRoomAction, EKeys::G);
		Context->MapKey(PauseAction, EKeys::P);
		Context->MapKey(PauseAction, EKeys::Tab);
		Context->MapKey(PauseAction, EKeys::Escape);

		DefaultMappingContext = Context;
	}
}

void AMTCharacter::RegisterMappingContext()
{
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			if (DefaultMappingContext)
			{
				Subsystem->AddMappingContext(DefaultMappingContext, 0);
			}
		}
	}
}

void AMTCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	EnsureRuntimeInputAssets();

	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AMTCharacter::HandleMove);
		EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &AMTCharacter::HandleLook);
		EIC->BindAction(JumpAction, ETriggerEvent::Started, this, &ACharacter::Jump);
		EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
		EIC->BindAction(InteractAction, ETriggerEvent::Started, this, &AMTCharacter::HandleInteract);
		EIC->BindAction(ResetRoomAction, ETriggerEvent::Started, this, &AMTCharacter::HandleResetRoom);
		EIC->BindAction(PauseAction, ETriggerEvent::Started, this, &AMTCharacter::HandlePause);
	}
}

void AMTCharacter::HandleMove(const FInputActionValue& Value)
{
	const FVector2D MovementVector = Value.Get<FVector2D>();
	if (Controller)
	{
		AddMovementInput(GetActorForwardVector(), MovementVector.Y);
		AddMovementInput(GetActorRightVector(), MovementVector.X);
	}
}

void AMTCharacter::HandleLook(const FInputActionValue& Value)
{
	const FVector2D LookAxis = Value.Get<FVector2D>();
	if (Controller)
	{
		AddControllerYawInput(LookAxis.X);
		AddControllerPitchInput(LookAxis.Y);
	}
}

void AMTCharacter::HandleInteract()
{
	if (InteractionComponent)
	{
		InteractionComponent->TryInteract();
	}
}

void AMTCharacter::HandleResetRoom()
{
	if (AMTGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<AMTGameMode>() : nullptr)
	{
		GM->ResetCurrentRoomBlocks();
	}
}

void AMTCharacter::HandlePause()
{
	if (AMTGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<AMTGameMode>() : nullptr)
	{
		GM->TogglePause();
	}
}
