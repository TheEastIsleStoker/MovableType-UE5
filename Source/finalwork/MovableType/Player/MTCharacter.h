#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "MTCharacter.generated.h"

class UCameraComponent;
class USceneComponent;
class UMTInteractionComponent;
class UInputMappingContext;
class UInputAction;
struct FInputActionValue;

UCLASS(Blueprintable)
class FINALWORK_API AMTCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AMTCharacter();

	virtual void BeginPlay() override;
	virtual void PawnClientRestart() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	UFUNCTION(BlueprintPure, Category = "MovableType|Player")
	UCameraComponent* GetFirstPersonCamera() const { return FirstPersonCamera.Get(); }

	UFUNCTION(BlueprintPure, Category = "MovableType|Player")
	USceneComponent* GetHoldPoint() const { return HoldPoint.Get(); }

	UFUNCTION(BlueprintPure, Category = "MovableType|Player")
	UMTInteractionComponent* GetInteractionComponent() const { return InteractionComponent.Get(); }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Player")
	TObjectPtr<UCameraComponent> FirstPersonCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Player")
	TObjectPtr<USceneComponent> HoldPoint;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Player")
	TObjectPtr<UMTInteractionComponent> InteractionComponent;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|Input")
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|Input")
	TObjectPtr<UInputAction> InteractAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|Input")
	TObjectPtr<UInputAction> ResetRoomAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "MovableType|Input")
	TObjectPtr<UInputAction> PauseAction;

protected:
	void EnsureRuntimeInputAssets();
	void RegisterMappingContext();

	void HandleMove(const FInputActionValue& Value);
	void HandleLook(const FInputActionValue& Value);
	void HandleInteract();
	void HandleResetRoom();
	void HandlePause();

	UPROPERTY(Transient)
	TArray<TObjectPtr<UObject>> RuntimeInputObjects;
};
