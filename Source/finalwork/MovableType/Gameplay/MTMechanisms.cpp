#include "MovableType/Gameplay/MTMechanisms.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	UStaticMesh* LoadDefaultCubeMesh()
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
		return CubeFinder.Succeeded() ? CubeFinder.Object : nullptr;
	}
}

// ============================================================================
// AMTBridgeMechanism
// ============================================================================

AMTBridgeMechanism::AMTBridgeMechanism()
{
	RequiredCharType = EMTCharType::Bridge;
	TransitionDuration = 0.85f;

	RootScene = CreateDefaultSubobject<USceneComponent>(TEXT("RootScene"));
	SetRootComponent(RootScene);

	BridgeMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BridgeMesh"));
	BridgeMesh->SetupAttachment(RootScene);
	BridgeMesh->SetRelativeScale3D(FVector(4.5f, 2.0f, 0.25f));
	if (UStaticMesh* Cube = LoadDefaultCubeMesh())
	{
		BridgeMesh->SetStaticMesh(Cube);
	}
}

void AMTBridgeMechanism::BeginPlay()
{
	InitialBridgeScale = BridgeMesh->GetRelativeScale3D();
	BridgeMIDs.Reset();
	const int32 NumMats = BridgeMesh->GetNumMaterials();
	for (int32 i = 0; i < NumMats; ++i)
	{
		if (UMaterialInstanceDynamic* MID = BridgeMesh->CreateAndSetMaterialInstanceDynamic(i))
		{
			BridgeMIDs.Add(MID);
		}
	}
	Super::BeginPlay();
}

void AMTBridgeMechanism::UpdateTransition(float Alpha)
{
	const float SmoothAlpha = FMath::InterpEaseInOut(0.0f, 1.0f, Alpha, 2.0f);
	const bool bVisible = SmoothAlpha > 0.02f;
	BridgeMesh->SetVisibility(bVisible, true);

	FVector NewScale = InitialBridgeScale;
	NewScale.Z = FMath::Lerp(FMath::Max(InitialBridgeScale.Z * 0.08f, 0.01f), InitialBridgeScale.Z, SmoothAlpha);
	BridgeMesh->SetRelativeScale3D(NewScale);

	BridgeMesh->SetCollisionEnabled(SmoothAlpha >= 0.35f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);

	for (TObjectPtr<UMaterialInstanceDynamic>& MID : BridgeMIDs)
	{
		if (IsValid(MID))
		{
			MID->SetScalarParameterValue(TEXT("DissolveAmount"), SmoothAlpha);
		}
	}
}

// ============================================================================
// AMTLiftMechanism
// ============================================================================

AMTLiftMechanism::AMTLiftMechanism()
{
	RequiredCharType = EMTCharType::Lift;
	TransitionDuration = 1.6f;

	RootScene = CreateDefaultSubobject<USceneComponent>(TEXT("RootScene"));
	SetRootComponent(RootScene);

	PlatformMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlatformMesh"));
	PlatformMesh->SetupAttachment(RootScene);
	PlatformMesh->SetRelativeScale3D(FVector(2.2f, 2.2f, 0.25f));
	PlatformMesh->SetCollisionProfileName(TEXT("BlockAll"));
	if (UStaticMesh* Cube = LoadDefaultCubeMesh())
	{
		PlatformMesh->SetStaticMesh(Cube);
	}
}

void AMTLiftMechanism::BeginPlay()
{
	StartRelativeLocation = PlatformMesh->GetRelativeLocation();
	Super::BeginPlay();
}

void AMTLiftMechanism::UpdateTransition(float Alpha)
{
	const float SmoothAlpha = FMath::InterpEaseInOut(0.0f, 1.0f, Alpha, 2.0f);
	const FVector TargetLoc = FMath::Lerp(StartRelativeLocation, StartRelativeLocation + ActiveRelativeOffset, SmoothAlpha);
	PlatformMesh->SetRelativeLocation(TargetLoc, false, nullptr, ETeleportType::None);
}

// ============================================================================
// AMTHeavyGateMechanism
// ============================================================================

AMTHeavyGateMechanism::AMTHeavyGateMechanism()
{
	RequiredCharType = EMTCharType::Heavy;
	TransitionDuration = 1.1f;

	RootScene = CreateDefaultSubobject<USceneComponent>(TEXT("RootScene"));
	SetRootComponent(RootScene);

	UStaticMesh* Cube = LoadDefaultCubeMesh();

	PressurePadMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PressurePadMesh"));
	PressurePadMesh->SetupAttachment(RootScene);
	PressurePadMesh->SetRelativeScale3D(FVector(1.4f, 1.4f, 0.14f));
	if (Cube)
	{
		PressurePadMesh->SetStaticMesh(Cube);
	}

	HeavyWeightMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeavyWeightMesh"));
	HeavyWeightMesh->SetupAttachment(RootScene);
	HeavyWeightMesh->SetRelativeLocation(WeightDropStartOffset);
	HeavyWeightMesh->SetRelativeScale3D(FVector(0.9f, 0.9f, 0.9f));
	if (Cube)
	{
		HeavyWeightMesh->SetStaticMesh(Cube);
	}

	GateMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GateMesh"));
	GateMesh->SetupAttachment(RootScene);
	GateMesh->SetRelativeLocation(FVector(260.0f, 0.0f, 180.0f));
	GateMesh->SetRelativeScale3D(FVector(0.4f, 3.2f, 3.6f));
	GateMesh->SetCollisionProfileName(TEXT("BlockAll"));
	if (Cube)
	{
		GateMesh->SetStaticMesh(Cube);
	}
}

void AMTHeavyGateMechanism::BeginPlay()
{
	InitialGateRelativeLocation = GateMesh->GetRelativeLocation();
	WeightMIDs.Reset();
	const int32 NumMats = HeavyWeightMesh->GetNumMaterials();
	for (int32 i = 0; i < NumMats; ++i)
	{
		if (UMaterialInstanceDynamic* MID = HeavyWeightMesh->CreateAndSetMaterialInstanceDynamic(i))
		{
			WeightMIDs.Add(MID);
		}
	}
	Super::BeginPlay();
}

void AMTHeavyGateMechanism::UpdateTransition(float Alpha)
{
	// First phase: manifest and drop the stone weight onto the pressure pad
	const float WeightAlpha = FMath::Clamp(Alpha / 0.45f, 0.0f, 1.0f);
	const float WeightSmooth = FMath::InterpEaseIn(0.0f, 1.0f, WeightAlpha, 2.2f);
	const bool bWeightVisible = Alpha > 0.02f;

	HeavyWeightMesh->SetVisibility(bWeightVisible, true);
	HeavyWeightMesh->SetCollisionEnabled(WeightAlpha > 0.5f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	HeavyWeightMesh->SetRelativeLocation(FMath::Lerp(WeightDropStartOffset, WeightRestOffset, WeightSmooth));

	for (TObjectPtr<UMaterialInstanceDynamic>& MID : WeightMIDs)
	{
		if (IsValid(MID))
		{
			MID->SetScalarParameterValue(TEXT("DissolveAmount"), WeightAlpha);
		}
	}

	// Second phase: slide stone gate open once weight presses pad
	const float GateAlpha = FMath::Clamp((Alpha - 0.35f) / 0.65f, 0.0f, 1.0f);
	const float GateSmooth = FMath::InterpEaseInOut(0.0f, 1.0f, GateAlpha, 2.0f);
	GateMesh->SetRelativeLocation(FMath::Lerp(InitialGateRelativeLocation, InitialGateRelativeLocation + GateOpenOffset, GateSmooth));
}
