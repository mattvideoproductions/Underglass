#pragma once
#include "Living.h"
#include "Jelly.h"
#include "Village.generated.h"
class UInstancedStaticMeshComponent; class UStaticMeshComponent; class UPointLightComponent; class UMaterialInstanceDynamic; class AUGProp;

/** Thimble Row: the town in the suitcase. Fourteen small people with a day each, the cog train they run, the market, the home, the well, the lamps and the bounce court. */
UCLASS() class UNDERGLASS_API AUGVillage : public AYield
{
	GENERATED_BODY()
public:
	void Prize(const FVector& P,int32 N);
	AUGVillage(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; virtual FVector SurfaceVelocity(const FVector& P) const override;
	enum EKind{Louse,Shield,Spring,Grub,Spider};
	enum EState{Go,Do,Look,Aside,Hide,Flung,Back,Rising,Help,Greet,Ride};
	enum EAct{Rest,Carry,Sweep,Fish,Hang,Sit,Gossip,Tread,Draw,Bathe,Play,Sell,Knit,Conduct,Measure,Snooze,Post};
	struct FStop{FVector2D At;EAct Act;float Dur;float Face;};
	struct FFolk
	{
		FString Name; EKind Kind=Louse; float Sc=1; TArray<FStop> Day; int32 Step=0; EState S=Do; float T=0,Phase=0,Clock=0;
		FVector P=FVector::ZeroVector,V=FVector::ZeroVector; float Yaw=0,Pitch=0,Curl=0,Ground=-2770,Still=0,Flip=0,Cool=0,NextTrace=0;
		FVector Foot[14],From[14],To[14]; float Lift[14]; TArray<FVector> Way; int32 Helps=-1; FVector Ride=FVector::ZeroVector; float Wave=0;
	};
	TArray<FFolk> Folk;
	// readings for the bot and for the report
	int32 Knocks=0,Rescues=0,Frights=0,Greets=0,Rings=0,LampsLit=0,WellState=0,Trades=0,Sleeps=0,Delivered=0,Nudges=0,Jams=0; float MaxFloat=0,MaxStill=0,CogSpeed=0; double MsSum=0; int32 MsN=0; float MsWorst=0; bool bJam=false,bEvening=false;
	void SetShown(bool b); void Evening(bool b){bEvening=b;for(bool&l:Lit)l=b;} float FlyT=-1,FlyLen=25; bool bFace=false; FVector2D FaceAt=FVector2D::ZeroVector; float FaceR=130; bool Arrived() const; int32 Tidied=0; bool Glowing() const;
private:
	TWeakObjectPtr<AJelly> J; bool bSetup=false; float Clock=0,ClockT=4*3600+600,SmashT=0,GreetT=0,GreetCool=0,Shut=0; int32 Rams=0; float RamT=0;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Isms; TArray<TArray<FTransform>> Buf;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Cogs; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Ropes; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Cloths; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Shutters; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Bulbs; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> BulbMat; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> WinMat; UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lights; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Brushes; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Gifts;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Eyes; UPROPERTY() TObjectPtr<UStaticMeshComponent> Treadle; UPROPERTY() TObjectPtr<UStaticMeshComponent> Plate; UPROPERTY() TObjectPtr<UStaticMeshComponent> Handle; UPROPERTY() TObjectPtr<UStaticMeshComponent> Ring; UPROPERTY() TObjectPtr<UStaticMeshComponent> HandH; UPROPERTY() TObjectPtr<UStaticMeshComponent> HandM; UPROPERTY() TObjectPtr<UStaticMeshComponent> Barrel; UPROPERTY() TObjectPtr<UStaticMeshComponent> Wheel; UPROPERTY() TObjectPtr<UStaticMeshComponent> Scare; UPROPERTY() TObjectPtr<UStaticMeshComponent> Thread;
	TArray<TWeakObjectPtr<AActor>> Loose; TWeakObjectPtr<AActor> Bucket,Parcel; FVector ParcelHome=FVector::ZeroVector; float ParcelSize=1;
	float CogA=0,LineS=0,LiftA=0,LiftV=0,RingZ=380,RingGoal=380,BarrelA=0,BarrelBeat=0,WheelA=0,Spin=0,ScareYaw=180,ScareGoal=180,BucketT=0,Pull=0,HomeIdle=0,PetalT=0,DrumCool=0,HandleWob=0,SoakT=0,WaterT=0; bool bGrab=false,bEveningWas=false;
	TArray<FTransform> Homes; float TidyT=1; int32 IdleBounce=0; bool Lit[6]={false,false,false,false,false,false}; int32 Traded[3]={0,0,0};
	UStaticMeshComponent* Mk(const TCHAR* Mesh,const FVector& At,const FRotator& R=FRotator::ZeroRotator,float Scale=1,bool Solid=false,bool Shadow=true);
	void Setup(); void People(); void Machine(float Dt); void Town(float Dt); void Things(float Dt); void Folks(float Dt); void One(int32 I,FFolk& F,float Dt); void Body(int32 I,FFolk& F,float Dt);
	void Route(FFolk& F,const FVector2D& To); void Next(FFolk& F); void To(FFolk& F,EState S){F.S=S;F.T=0;} void Fling(int32 I,const FVector& Vel); void Cheer(float Secs); void Smash(); float GroundAt(const FVector& P,float Old) const; void Rope(int32& N,const FVector& A,const FVector& B,float Sag,int32 Segs,float Thick=1); bool Gone(AActor* A) const;
};
