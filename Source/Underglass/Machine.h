#pragma once
#include "GameFramework/Actor.h"
#include "Rope.h"
#include "Machine.generated.h"
class AUGProp; class UStaticMeshComponent; class UInstancedStaticMeshComponent; class UBoxComponent; class AJelly; class ACameraActor;

/** Machine A on the school desk. Every link moves the next by contact, thread or weight. This actor builds it, carries the thread's load, turns the wheels by what the thread pays out, and otherwise only watches. */
UCLASS() class UNDERGLASS_API AMachine : public AActor
{
	GENERATED_BODY()
public:
	AMachine(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	void ResetAll(); void Log() const;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bFollowCamera=true;
	int32 Stage=0,Fallen=0; float RunT=0,DoneT=-1,MaxV=0,Ms=0; bool bJammed=false;
	struct FPart{AUGProp* A=nullptr;FTransform Home;float Away=0;};
	TArray<FPart> Parts;
	UPROPERTY() TArray<TObjectPtr<AActor>> Keep;
	AUGProp *Weight=nullptr,*TroughB=nullptr,*Marble=nullptr,*Cap=nullptr,*Peg=nullptr,*Reel=nullptr,*Lid=nullptr;
	TArray<AUGProp*> Dom;
private:
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Thread; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Wheels; UPROPERTY() TObjectPtr<UStaticMeshComponent> Bell; UPROPERTY() TObjectPtr<UStaticMeshComponent> Water; UPROPERTY() TObjectPtr<UStaticMeshComponent> Sprout; UPROPERTY() TObjectPtr<UBoxComponent> Bridge; UPROPERTY() TObjectPtr<ACameraActor> Eye;
	FUGRope R0,R1,R2; float Quiet=0,FarT=0,Sprouting=-1,CamHold=0,BellCool=0,WheelA=0; bool bDirty=false,bWatching=false,bRewarded=false; TWeakObjectPtr<AJelly> J;
	FVector At(float X,float Y,float Z) const { return GetActorLocation()+FVector(X,Y,Z); }
	AUGProp* Loose(const TCHAR* Mesh,const FVector& Centre,const FRotator& R,float Mass,FName Stuff,bool Hold=false);
	UStaticMeshComponent* Still(const TCHAR* Mesh,const FVector& P,const FRotator& R=FRotator::ZeroRotator,const FVector& S=FVector::OneVector,bool Solid=true);
	void Hinge(AUGProp* P,const FVector& Pivot,const FVector& Axis); void Slide(AUGProp* P,const FVector& Axis,float Travel);
	bool bSet=false; int32 ResetAgain=0; void Setup(); void Cord(float Dt); void Watch(float Dt); void Camera(float Dt); void Reward();
};
