#pragma once
#include "Living.h"
#include "Jelly.h"
#include "Story.generated.h"
class UInstancedStaticMeshComponent;

/** Every dew drop in the house: hangs, trembles when things land nearby, leaps into the jelly and becomes part of it. */
UCLASS() class UNDERGLASS_API ADew : public AActor
{
	GENERATED_BODY()
	bool bSat=false;
public:
	ADew(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FVector4> Drops; UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Ism; int32 Taken=0,Total=0; /** water that left the jelly: it can be drunk again */ void Spill(const FVector& P,const FVector& V,float R,float Wait=1.1f);
private:
	struct FD{FVector P,V;float R;uint8 S;float T;float Hold=0;bool Extra=false;float Age=0;}; TArray<FD> D; TWeakObjectPtr<AJelly> J; float Chain=0;int32 Run=0;
};

/** Where an ability lives in the world: comb honey, crushed mint, foxfire. */
UCLASS() class UNDERGLASS_API AEssenceSource : public AActor
{
	GENERATED_BODY()
public:
	AEssenceSource(); virtual void Tick(float Dt) override; virtual void BeginPlay() override;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) EEssence Kind=EEssence::Honey; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Seconds=26; UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Blob; UPROPERTY(VisibleAnywhere) TObjectPtr<class UPointLightComponent> Light;
private: float Away=0,Grow=1; FVector Home;
};

/** The full watering can. Heavy: it takes a grown jelly, or a clever one, to put it over the edge. */
UCLASS() class UNDERGLASS_API ACan : public AUGProp
{
	GENERATED_BODY()
public:
	ACan(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; float Water=16; bool bSpilling=false;
};

UCLASS() class UNDERGLASS_API AStory : public AActor
{
	GENERATED_BODY()
public:
	AStory(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; static AStory* Get(const UWorld* W);
	struct FGoal{FString Text;FVector At;bool Done;FString How;int32 Id=0;}; float StuckT=0,WasGoal=0; float HeldT=0; bool bSpat=false; int32 Bubbles=0,Idea=0,IdeaOf=-1,FellN=0; bool Quiet_=false; bool bHeavy=false; TArray<FGoal> Goals(); float GoalT=-1;
	float RideT=-1,RideS=1; UPROPERTY() TObjectPtr<class APool> Basin; UPROPERTY() TObjectPtr<class APool> TopBowl; UPROPERTY() TObjectPtr<class APool> Dish; bool bDish=false; float FogWas=-1; void Water(float Dt); static constexpr float RideEnd=30.5f; FVector RideP=FVector::ZeroVector; FVector RidePath(float t) const; void Ride(float Dt);
	enum EStep{Can=0,Bell=1,Pipe=2,Finale=3}; bool Done[4]={false,false,false,false};
	void Complete(int32 I,const FVector& Look); void Say(const FString& Big,const FString& Small,float Secs=4); void Note(FName Id,const FString& Text);
	/** 0 dry and tired, 1 alive. Drives moss, leaf colour and light everywhere. */
	float Life=0,LifeGoal=0; FString Big,Small,NoteText; float SayT=0,SayLen=1,NoteT=0,NoteLen=4.5f; TSet<FName> Notes; float Play=0; bool bNoSave=false; ADew* Dew=nullptr; FString Hint; float HintT=0;
	void Shot(const FVector& From,const FVector& At,float Secs,TFunction<void()> Then=nullptr);
	bool Cinema(FMinimalViewInfo& Out,float Dt); float Bars=0;
	void Save(); void Load(); void CancelShots(){Shots.Empty();} int32 Shots_() const{return Shots.Num();} int32 Woken() const{return Done[0]+Done[1]+Done[2];} /** how big the water found so far lets the body grow */ float Cap() const{static const float K[]={1.35f,1.9f,2.7f,3.6f};return Done[Finale]?5.f:K[Woken()];} int32 Stage=1;
	/** what is left of Wren and Nan: eight things that remember */ int32 Remembered() const; static constexpr int32 MemoryCount=8; void Next(const FString& B,const FString& S,float T=6){Queue.Add({B,S,T});}
private:
	struct FLine{FString B,S;float T;}; TArray<FLine> Queue; float Gap=0; int32 Intro=0; void Memories(float Dt); void Boat(); bool bBoat=false; UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> Glow;
	TWeakObjectPtr<AJelly> J; struct FShot{FVector From,At;float Len,T;TFunction<void()> Then;}; TArray<FShot> Shots; FVector CP,CA; float Mix=0; float SlowT=0; public: /** the cannonball contest: every dive after the big one gets marks out of ten */ void Dive(const FVector& P); float BestDive=0,LastDive=0,DiveTop=-1e9f,DiveCool=0; int32 Dives=0; float FillT=-1; float FarT=0; float FellT=0,HighT=0; FVector HighP=FVector::ZeroVector; bool bFar=false; TArray<TWeakObjectPtr<AActor>> Far; bool bBound=false; float HintClock=0; int32 HintStep=0;
public: UPROPERTY() TObjectPtr<class APool> CanPool; private: UPROPERTY() TObjectPtr<class UMaterialParameterCollection> Mpc; void Bind(); void Hints(float Dt);
};
