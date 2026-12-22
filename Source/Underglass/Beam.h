#pragma once
#include "Living.h"
#include "Beam.generated.h"
class UProceduralMeshComponent; class UInstancedStaticMeshComponent; class USpotLightComponent; class UPointLightComponent; class UMaterialInstanceDynamic; class AJelly;

/** A shaving mirror in a clip: the jelly pushes the lolly stick at its foot and the glass turns. A notch catches it where the light is wanted. */
UCLASS() class UNDERGLASS_API AMirrorStand : public AYield
{
	GENERATED_BODY()
public:
	AMirrorStand(); virtual void Tick(float Dt) override; virtual void Load(const FVector& P,const FVector& I,float Dt) override; virtual FVector SurfaceVelocity(const FVector& P) const override;
	UPROPERTY() TObjectPtr<USceneComponent> Root; UPROPERTY() TObjectPtr<UStaticMeshComponent> Stand; UPROPERTY() TObjectPtr<UStaticMeshComponent> Disc;
	/** yaw of the glass is Notch+Turn */
	void Set(float InNotch,float Pitch,float Height,float Start,float Lo,float Hi); float Turn=0,W=0,Notch=0,Lo=-14,Hi=70; bool bNotched=false;
private: float Tq=0,Click=0;
};

/** Sunlight as a thing: it leaves a chink in the paint, bends, bounces, splits and colours at whatever it meets, and whoever it lands on answers. */
/** Two things to stand on that give: a sagging rule bridge and a spool on a thread. */
UCLASS() class UNDERGLASS_API ALtToy : public AYield
{
	GENERATED_BODY()
public:
	ALtToy(); virtual void Tick(float Dt) override; virtual void Load(const FVector& P,const FVector& I,float Dt) override; virtual FVector SurfaceVelocity(const FVector& P) const override;
	void Bridge(const FVector& A,const FVector& B); void Swing(const FVector& Pivot,float Len);
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	FVector A=FVector::ZeroVector,B=FVector::ZeroVector; TArray<float> Z,V; FVector2D Ang=FVector2D::ZeroVector,AV=FVector2D::ZeroVector; float Len=0,T=0,MaxSag=0;
};

UCLASS() class UNDERGLASS_API ABeam : public AActor
{
	GENERATED_BODY()
public:
	ABeam(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; static ABeam* Get(const UWorld* W);
	/** colour as a mask: 1 red, 2 green, 4 blue, 7 white */
	struct FSeg{FVector A,B;float R0,R1,Half,Reach,Power,Lens;uint8 Mask;bool End;FVector N;};
	struct FRecv{FName Id;FVector P;float R=90;uint8 Need=0;float MinLens=0;bool Heat=false,Latch=false;float Dwell=.5f,Charge=0;bool Lit=false,Done=false;};
	struct FHole{FVector P;uint8 Mask=7;bool Open=true;float Rad=34;};
	struct FFilter{FVector P,N;float R;uint8 Mask;};
	struct FDoor{TWeakObjectPtr<UStaticMeshComponent> C;FVector Shut,Raise;float T=0;bool Open=false;};
	TArray<FSeg> Segs; TArray<FRecv> Recv; TArray<FHole> Holes; TArray<FFilter> Filters; TArray<FVector> Prisms; TArray<FDoor> Doors;
	float Ms=0,MsMax=0; int32 LitEnds=0; bool bSun=false; float StepL=0; int32 Cracks=0;
	FRecv* Find(FName Id); FVector At(float x,float y,float z) const{return GetActorLocation()+FVector(x,y,z);} void Reset();
private:
	TWeakObjectPtr<AJelly> J; FVector S=FVector(.714,-.558,-.423),Lc=FVector::ZeroVector; float Clock=0,Drip=0,ShutT=0,FlakeT=-1,Silly=0; bool bJam=false,bKnocked=false,bRead=false;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Fx; UPROPERTY() TObjectPtr<UProceduralMeshComponent> Print; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Motes; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Flakes;
	UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Spots; UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Bounce;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Blades; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Leaves; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Vine; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Flame; UPROPERTY() TObjectPtr<UPointLightComponent> Flicker; UPROPERTY() TObjectPtr<UStaticMeshComponent> Seal; UPROPERTY() TObjectPtr<UStaticMeshComponent> Match; UPROPERTY() TObjectPtr<UStaticMeshComponent> Stopper; UPROPERTY() TObjectPtr<UStaticMeshComponent> Drop; UPROPERTY() TObjectPtr<AMirrorStand> Mirror;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Gems; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Wings;
	struct FFlake{FVector P,V;FRotator R,Wr;float S;}; TArray<FFlake> Fl; TArray<float> Lv; float VineT=0,WakeT=0,DropA=0,DropV=0,GrowT=0;
	UStaticMeshComponent* Mk(const TCHAR* Mesh,const FVector& P,const FRotator& R=FRotator::ZeroRotator,float Scale=1,bool Solid=true); FVector Scale3(float s) const{return FVector(s);}
	void Trace(float Dt); void Receive(float Dt); void Draw(float Dt); void Act(float Dt); void Door(int32 I); void Paper(float Dt);
public:
	// bot only: walk to a spot by pressing the real W A S D keys, braking with them too
	double TickSum=0; int Ticks=0; void Walk(float Dt); void WalkKeys(int Mask); FVector2D Goal=FVector2D::ZeroVector; bool bWalk=false,bLure=false,bThere=false; float WalkT=0; int Held=0;
};
