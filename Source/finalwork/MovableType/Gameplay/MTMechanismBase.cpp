#include "MovableType/Gameplay/MTMechanismBase.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

AMTMechanismBase::AMTMechanismBase()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
}

void AMTMechanismBase::BeginPlay()
{
	Super::BeginPlay();
	TransitionAlpha = bIsActivated ? 1.0f : 0.0f;
	UpdateTransition(TransitionAlpha);
}

void AMTMechanismBase::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	const float TargetAlpha = bIsActivated ? 1.0f : 0.0f;
	const float SafeDuration = FMath::Max(TransitionDuration, 0.05f);
	const float Step = DeltaTime / SafeDuration;

	if (FMath::IsNearlyEqual(TransitionAlpha, TargetAlpha, KINDA_SMALL_NUMBER))
	{
		TransitionAlpha = TargetAlpha;
		UpdateTransition(TransitionAlpha);
		SetActorTickEnabled(false);
		return;
	}

	TransitionAlpha = FMath::FInterpConstantTo(TransitionAlpha, TargetAlpha, DeltaTime, 1.0f / SafeDuration);
	if (FMath::Abs(TransitionAlpha - TargetAlpha) <= Step * 0.5f)
	{
		TransitionAlpha = TargetAlpha;
	}

	UpdateTransition(TransitionAlpha);

	if (FMath::IsNearlyEqual(TransitionAlpha, TargetAlpha, KINDA_SMALL_NUMBER))
	{
		SetActorTickEnabled(false);
	}
}

void AMTMechanismBase::SetActivated(bool bNewActive, EMTCharType SourceChar)
{
	if (bNewActive && RequiredCharType != EMTCharType::None && SourceChar != RequiredCharType)
	{
		return;
	}

	if (bIsActivated == bNewActive)
	{
		return;
	}

	bIsActivated = bNewActive;
	SetActorTickEnabled(true);

	if (bIsActivated)
	{
		if (ActivateVFX)
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, ActivateVFX, GetActorLocation(), GetActorRotation());
		}
		if (ActivateSound)
		{
			UGameplayStatics::PlaySoundAtLocation(this, ActivateSound, GetActorLocation());
		}
	}
	else if (DeactivateSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, DeactivateSound, GetActorLocation());
	}

	BP_OnActivationChanged(bIsActivated);
}
