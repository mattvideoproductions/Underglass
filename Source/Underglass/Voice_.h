#pragma once
#include "Subsystems/WorldSubsystem.h"
#include "Components/SynthComponent.h"
#include "Voice/Vox.h"
#include "Voice_.generated.h"
class AJelly; class AUGProp; struct FJellyEvent;

/** The one layer: the engine-neutral synthesiser (Voice/) as an Unreal sound generator. Spatialisation and space are its own. */
UCLASS() class UNDERGLASS_API UUGVoiceSynth : public USynthComponent
{
	GENERATED_BODY()
public:
	UUGVoiceSynth(const FObjectInitializer& O);
	virtual bool Init(int32& SampleRate) override; virtual int32 OnGenerateAudio(float* Out,int32 Num) override;
};

/** Watches what is really happening (the jelly's body, every physics hit, rolling things, small animals, water) and tells the synthesiser.
 *  Under a bot it also writes every message to Saved/UG/<script>/sound.log, which Tools/voice_render turns into the same sound. */
UCLASS() class UNDERGLASS_API UUGVoice : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual bool ShouldCreateSubsystem(UObject* O) const override; virtual void Tick(float Dt) override; virtual void Deinitialize() override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UUGVoice,STATGROUP_Tickables); }
	static void Prepare();
	void Family(const UObject* Ctx,const FString& Fam,const FVector& P,float Vol,float Pitch);
	void Contact(const UObject* Ctx,FName Stuff,const FVector& P,float Speed,float Mass,float SizeUU,bool bSoft);
	void Loop(const FString& Fam,uint32 Key,const FVector& P,float Level,float Rate,float SizeUU,FName Stuff);
	UFUNCTION() void OnHit(UPrimitiveComponent* Me,AActor* Other,UPrimitiveComponent* O,FVector Impulse,const FHitResult& H);
	void OnBroke(AUGProp* Prop);
	void Mark(bool bStart); void Save(); void SetProbe(bool b){bProbe=b;} void Report() const;
	int32 Hits=0,Missing=0;
private:
	struct FPend{int Fam=-1;int Mat=0;FVector P;float S=1,Size=100,Pitch=1,Hard=1,Wet=-1;uint32 Key=0;bool Detail=false;TWeakObjectPtr<const AActor> Who;};
	TArray<FPend> Pend; TSet<FString> Unknown; TArray<FString> Lines;
	struct FPair{float T=0,S=0;}; TMap<uint64,FPair> Pairs;
	struct FProp{TWeakObjectPtr<AUGProp> A;int Mat=0;float Size=50;bool Marble=false;}; TArray<FProp> Props; TMap<FString,int32> ByName;
	struct FMover{TWeakObjectPtr<AActor> A;FVector Last=FVector::ZeroVector;float Acc=0;uint8 Flag=0;}; TArray<FMover> Movers;
	TWeakObjectPtr<AJelly> J; UPROPERTY() TObjectPtr<UUGVoiceSynth> Synth; UPROPERTY() TObjectPtr<AActor> Holder;
	FVector Ear=FVector::ZeroVector,Right=FVector::RightVector,PrevVel=FVector::ZeroVector; TSet<FString> Touched; float T=0,ScanT=0,SpaceT=0,Bench=0,Tube=0,Drip[5]={1,2.3f,3.1f,4.7f,2};
	int32 SizeStage=-1; bool bAim=false; float AimSeen=0,WringT=0,LitT=0,BirdT=6,IronT=11,GustT=17,FarT=4;
	int32 PrevTouch=0,PrevAnch=0; float PrevY=0; bool bClench=false,bLog=false,bBound=false,bProbe=false; double CostSum=0; int32 CostN=0; double Worst=0,ProbeMs=0,ProbeSec=0; float ProbePeak=0,ShardT=0,Budget=8,PeelT=-1; int32 ShardN=0;
	void Start(); void Scan(); void Send(const Vox::Cmd& C); void Flush(); void Body(float Dt); void World_(float Dt); void Space(float Dt); void Duck();
	void OnJelly(const FJellyEvent& E);
	float WetAt(const FVector& P) const; float Blocked(const FVector& P,const AActor* Who) const;
	float LastSet[4]={-1,-1,-1,-1},Base[4]={0,0,0,0};
};
