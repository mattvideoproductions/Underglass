#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "Gel/GelSolver.h"
#include "ProceduralMeshComponent.h"
#include "Async/Future.h"
#include "Tasks/Task.h"
#include "Math/Float16.h"
#include "Jelly.generated.h"
class UCameraComponent; class USphereComponent; class UMaterialInstanceDynamic; class UVolumeTexture; class UTexture2D; class UInstancedStaticMeshComponent; class ADirectionalLight;

UENUM(BlueprintType) enum class EEssence : uint8 { None, Honey, Frost, Glow };

/** What the player (or the bot, through the same keys) is asking for this frame. */
struct FJellyIntent { FVector2D Move=FVector2D::ZeroVector; FVector2D Look=FVector2D::ZeroVector; float Wheel=0; bool Jump=false,JumpUp=false,Aim=false,Catch=false,Fire=false,Clench=false,Puddle=false,Reset=false; };

/** One landing, peel or scrape, for sound and goo to react to. */
struct FJellyEvent { enum EKind{Splat,Jump,Launch,Peel,Grab,Puddle,Reform,Hurt} Kind; FVector P,N; float Power; };

UCLASS()
class UNDERGLASS_API AJelly : public APawn
{
	GENERATED_BODY()
public:
	int32 CamFrames=0;
	struct FCut{TWeakObjectPtr<UStaticMeshComponent> C;TArray<TWeakObjectPtr<UMaterialInterface>> Was,Now;float Left=0;}; TArray<FCut> Cuts; UPROPERTY() TMap<TObjectPtr<UMaterialInterface>,TObjectPtr<UMaterialInstanceDynamic>> CutOf; UPROPERTY() TObjectPtr<UMaterialInterface> CutMat; UPROPERTY() TObjectPtr<UMaterialInterface> SurfMat; bool bLens=false; bool CamSweep(FHitResult& H,const FVector& A,const FVector& B,float R); void Cutaway(float Dt); int32 CamBlind=0;
	int32 CamBuried=0;
	AJelly();
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void EndPlay(const EEndPlayReason::Type R) override;
	virtual void CalcCamera(float Dt, FMinimalViewInfo& Out) override;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Probe;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UProceduralMeshComponent> Skin;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UProceduralMeshComponent> Shade; UPROPERTY() TObjectPtr<class UDecalComponent> Contact; UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> ContactMat;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Arc;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Cam;

	Gel::Solver Body;
	FJellyIntent In; bool bInputLocked=false;
	EEssence Essence=EEssence::None; float EssenceTime=0;
	float Size=1.f, SizeGoal=1.f, Wring=0; bool bTight=false;            // from dew
	float AimPower=.45f, Charge=0, Melt=0;   // 0..1
	float FaceYaw=0, FacePitch=0, Blink=0;
	bool bFree=false; FVector FreeP=FVector::ZeroVector; FRotator FreeR=FRotator::ZeroRotator; float FreeFov=50,FreeFocus=600; // bot beauty camera
	FVector2D View=FVector2D(0,-14); float Zoom=520;
	FVector LookAt=FVector::ZeroVector; float LookAtWeight=0;  // eyes glance at things worth noticing
	bool bGrounded=false; float VaultT=0,VaultLook=0,ClimbT=0,ClimbZ=0; int32 VaultN=0,Vaults=0; FVector VaultA=FVector::ZeroVector,VaultB=FVector::ZeroVector,VaultE=FVector::ZeroVector; float AirTime=0, SolveMs=0, SkinMs=0, ContactMs=0;
	TArray<FJellyEvent> Events;              // drained by the presentation layer each frame
	DECLARE_MULTICAST_DELEGATE_OneParam(FOnJellyEvent,const FJellyEvent&); FOnJellyEvent OnEvent;

	FVector Com() const { return FVector(Body.Com.x,Body.Com.y,Body.Com.z); }
	FVector Vel() const { return FVector(Body.Vel.x,Body.Vel.y,Body.Vel.z); }
	FVector Up() const { return FVector(Body.SupportN.x,Body.SupportN.y,Body.SupportN.z); }
	void Poke(); int32 PokeAll=0; float Stop() const{return FStop;}
	void Contain(); void Place(const FVector& P); void Kick(const FVector& DeltaV); void Hurt(const FVector& From,float Power);
	FVector LaunchVelocity() const; FString BodyName(int32 i) const{return Bodies.IsValidIndex(i)&&Bodies[i].IsValid()?GetNameSafe(Bodies[i]->GetOwner()):FString();}
	void Emit(FJellyEvent::EKind K,const FVector& P,const FVector& N,float Pow);
private:
	void ReadInput(); void Verbs(float Dt); void GatherContacts(float Dt); void PushWorld(); void Face(float Dt); void Render(float Dt); void SunSample(); void DrawArc();
	int32 BodyId(UPrimitiveComponent* C);
	TArray<TWeakObjectPtr<UPrimitiveComponent>> Bodies; TMap<TWeakObjectPtr<UPrimitiveComponent>,int32> BodyIndex;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat; UPROPERTY() TObjectPtr<UVolumeTexture> FieldTex; UPROPERTY() TObjectPtr<UTexture2D> DataTex;
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> Mpc;
	TWeakObjectPtr<ADirectionalLight> Sun; float SunVis=1;
	std::vector<Gel::V3> SkP,SkN; std::vector<int> SurfFace; std::vector<Gel::V3> SurfN;
	TArray<FVector> MP,MN; TArray<FVector2D> UV; TArray<FLinearColor> Col; TArray<FProcMeshTangent> Tan; TArray<int32> Tri;
	struct FBub{int T;float B[4];float R;}; TArray<FBub> Bubs;
	Gel::Field Field; void UpdateField(); void FinishField(); UE::Tasks::FTask FieldJob; bool bField=false; std::vector<Gel::V3> FieldP,FieldNm; TArray<FFloat16> FieldH; FDelegateHandle PostTick;
	UPROPERTY() TObjectPtr<class UDecalComponent> Caustic; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> CausticMat;
	TMap<int32,float> HitPeak; TSet<int32> TouchedNow,TouchedBefore; float LastDt=.016f;
	float OutFor=0, Quiet=0, WringOut=0, JumpHold=0, Coyote=0, SinceJump=9, Idle=0, BlinkT=2, FaceWant=0, PrevVn=0, Wobble=0; bool bWasFire=false,bWasSpace=false,bWasTouch=false,bGrip=false,bWasMelt=false;
	FVector EyeP[2],EyeD=FVector::ForwardVector,CamPos=FVector::ZeroVector,CamTarget=FVector::ZeroVector,Safe=FVector::ZeroVector,PrevVel=FVector::ZeroVector; float EyeR=11.5f,EyeDist[2]={40,40}; float SeatY=0,SeatP=0,SeatT=0,CamYawV=0,CamLiftV=0,FocusD=0,LookT=0,BlockT=0,FStop=0; FVector CamPush=FVector::ZeroVector; int32 Pokes=0,PokeLine=0; double PokeAt=-9; float CamDist=520,CamLift=0,CamYaw=0; bool bCamInit=false;
};
