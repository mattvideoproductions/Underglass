#pragma once
#include "Underglass.h"
#include "Living.h"
#include "Jelly.h"
#include "Critter.generated.h"
/** Hard-shelled animals as jointed plates, posed by code. Walks over anything: every step it feels for the ground under it. */
UCLASS(Abstract) class UNDERGLASS_API ACritter : public AYield
{
	GENERATED_BODY()
public:
	ACritter(); virtual void Tick(float Dt) override; virtual FVector SurfaceVelocity(const FVector& P) const override { return Vel+FVector::CrossProduct(FVector(0,0,Turn),P-GetActorLocation()); }
	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Root; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Size=1;
protected:
	struct FPart{FString Name;int32 Parent=-1;FTransform Rel;FVector Axis;float Curl=0;FQuat CurlQ=FQuat::Identity;bool HasCurlQ=false;float A=0;FQuat Extra=FQuat::Identity;TWeakObjectPtr<UStaticMeshComponent> C;FTransform W;}; TArray<FPart> Parts; TMap<FString,int32> Ix;
	void Rig(const TCHAR* Animal); void Pose(); FPart* P(const FString& Nm){auto*i=Ix.Find(Nm);return i?&Parts[*i]:nullptr;}
	bool Feel(FVector& At,FVector& N,const FVector& From,float Up,float Down) const; bool Walk(float Dt,const FVector& To,float Speed,float TurnRate); AJelly* J() const; void Smaller(FCollisionQueryParams& Q) const; mutable TArray<TWeakObjectPtr<AActor>> Near; mutable double NearAt=0;
	FVector Vel=FVector::ZeroVector,N=FVector::UpVector,Home=FVector::ZeroVector,Goal=FVector::ZeroVector; float Yaw=0,Turn=0,Gait=0,T=0,Clock=0; float CurlA=0,Steer=0,SteerS=0,Smooth=1,SteerT=0,EyeT=0,Side=1,Stuck=0,Climb=0,Force=0,SizeR=20; FQuat Spin=FQuat::Identity; float Lift=0; FVector Pivot=FVector::ZeroVector;
};
UCLASS() class UNDERGLASS_API AWoodlouse : public ACritter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; virtual void Load(const FVector& P,const FVector& I,float Dt) override; virtual FVector SurfaceVelocity(const FVector& P) const override;
private: enum ES{Wander,Curling,Ball,Uncurl,Flipped} S=Wander; FVector BV=FVector::ZeroVector; float Cool=0; bool bAngry=false;
};
UCLASS() class UNDERGLASS_API ASnail : public ACritter
{
	GENERATED_BODY()
public: FVector TurnAt=FVector::ZeroVector;
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FVector> Path;
int32 Turns=0; double Gone=0; FVector Seen_=FVector::ZeroVector;
private: int32 At=0,Way=1,WasAt=-1; float Best=0,NoWay=0; float Shy=0,ShyS=0,LookS=0; FVector Last=FVector::ZeroVector;
};
/** The seized standpipe. Three hard rams and it gives. */
UCLASS() class UNDERGLASS_API AStandpipe : public AYield
{
	GENERATED_BODY()
public:
	AStandpipe(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; void Ram(const FVector& V); int32 Hits=0; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Bits;
private: float Gush=0; FVector2D L=FVector2D::ZeroVector,LV=FVector2D::ZeroVector,L0=FVector2D::ZeroVector;
};
UCLASS() class UNDERGLASS_API ABeetle : public ACritter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; bool Green(AActor* A); bool Run_(const FVector& D); UPROPERTY() TArray<AActor*> Greens; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Arena=1500; int32 State() const { return (int32)S; } int32 Freed=0; void Wedged(const FVector& At,float Yw){SetActorLocation(At);Yaw=Yw;To(Dazed);}
private: enum ES{Sleep,Rouse,Stalk,Aim,Charge,Dazed,Leave,Gone,Free} S=Sleep; bool Fits(const FVector& P,float Yw); void PullFree(); FVector FreeTo=FVector::ZeroVector; float FreeYaw=0,FitT=0,Wedge=0; int32 Jam=0; FVector Dir=FVector::ForwardVector; float Jaw=0,Wing=0,Step=0; bool bHit=false; float SeenT=0,Since=0,LostT=0; TWeakObjectPtr<AStandpipe> Pipe_; void To(ES Ns){UE_LOG(LogUG,Display,TEXT("beetle %d>%d after %.1fs at %s"),(int)S,(int)Ns,T,*GetActorLocation().ToCompactString());S=Ns;T=0;}
};
