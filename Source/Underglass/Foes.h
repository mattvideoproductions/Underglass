#pragma once
#include "Critter.h"
#include "Foes.generated.h"
class UInstancedStaticMeshComponent; class UMaterialInstanceDynamic; class UStaticMesh;

/** The bead of gel something took out of you. It rolls; touch it and it is yours again. */
UCLASS() class UNDERGLASS_API AFoeBit : public AActor
{
	GENERATED_BODY()
public:
	AFoeBit(); virtual void Tick(float Dt) override; void Fill(float InAmount,const FVector& Throw);
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Ball; float Amount=0,Age=0,Rad=12;
};

/**
 * A jumping spider. She has a day of her own (grooms, lays silk, basks, drinks), turns her whole body to look at you,
 * moves when you are not looking, crouches to warn, pounces on a true arc and drinks. Knock her hard and she lands on her back.
 */
UCLASS() class UNDERGLASS_API AFoeSpider : public ACritter
{
	GENERATED_BODY()
public:
	enum EFoe{Day,Notice,Stalk,Crouch,Pounce,Latched,Miss,Tumble,OnBack,Flip,Retreat,Dance,Flee,Startle,Gummed,Shiver,Gaze,Study,Thank};
	enum EAct{ALook,AGroom,ASilk,ABask,ADrink,NumAct};
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; virtual FVector SurfaceVelocity(const FVector& P) const override;
	void Relocate(const FVector& At,float InYaw); void SetAct(int32 A,float Secs=8);
	EFoe St=Day; int32 Act=ALook; float StT=0;
	int32 Pounces=0,Hits=0,Misses=0,Offs=0,OffMask=0,Tumbles=0,Shadows=0,Overlaps=0,ActMask=0,StateMask=1; float WatchMoved=0,Drunk=0,CrouchSeen=0,MinTell=99;
private:
	struct FLeg{FVector Foot=FVector::ZeroVector,From=FVector::ZeroVector,To=FVector::ZeroVector;float T=1;float Raise=0;bool Down=true;};
	FLeg Legs[8];
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Head; UPROPERTY() TObjectPtr<UStaticMeshComponent> Abdomen; UPROPERTY() TObjectPtr<UStaticMeshComponent> Soft;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Palps; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Eyes; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Seg;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> EyeMat; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Line; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Nest; UPROPERTY() TObjectPtr<UStaticMeshComponent> Drop;
	FVector Ctr=FVector::ZeroVector,Vl=FVector::ZeroVector,Spn=FVector::ZeroVector,Spot=FVector::ZeroVector,Anchor=FVector::ZeroVector,Aim=FVector::ZeroVector,LatchDir=FVector::UpVector,PrevJV=FVector::ZeroVector,LastAt=FVector::ZeroVector,ShadowAt=FVector::ZeroVector,HopFrom=FVector::ZeroVector,HopTo=FVector::ZeroVector;
	FQuat Qn=FQuat::Identity; bool bMet=false,bThanks=false; float StudyT=0; UPROPERTY() TObjectPtr<UStaticMeshComponent> Button;
	float ActT=0,ActLen=8,HeadY=0,HeadP=0,HeadR=0,WantY=0,WantP=0,Sacc=0,Crouched=0,Abd=0,Bask=0,Lower=0,WatchT=0,Gone=0,Cool=0,HitCool=0,NestT=0,SilkT=0,ClenchT=0,Allow=0,LineT=0,Scan=0,ShadowT=0,HopT=1,Glint=0,SlideT=0,Blind=0;
	bool bSoft=false,bWatched=false,bBound=false,bShadowAim=false,bSplatWall=false,bFirst=true; int32 NestN=0;
	UStaticMeshComponent* Add(const TCHAR* Mesh,bool bSolid);
	void To(EFoe Next); void Ends(bool bHarmed); void ThrowOff(int32 Why,const FVector& V,bool bGiveBack=true); void Knock(const FVector& V,float Power);
	bool Watched(AJelly* Jy) const; bool Sees(AJelly* Jy) const; float WetAt(const FVector& At) const; void Hop(const FVector& To,float Secs);
	void Think(float Dt,AJelly* Jy); void Body(float Dt,AJelly* Jy); void LegPose(float Dt,AJelly* Jy,float U);
	bool Ground(const FVector& Around,const FVector& Up,FVector& Out) const;
};

/**
 * A stone centipede out of a crack in the floor. It tastes where you have been and follows it, round corners and up whatever you climbed.
 * Water washes the trail away. It hates light and hard landings, and when you are big enough you can pin it.
 */
UCLASS() class UNDERGLASS_API AFoeCentipede : public AYield
{
	GENERATED_BODY()
public:
	enum ECe{Rest,Patrol,Drink,Groom,Follow,Search,Rear,Strike,Flinch,Curl,Whip,Retreat,Flee,Pinned,Gone,Frozen,Probe,Home_,Eat};
	AFoeCentipede(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; virtual FVector SurfaceVelocity(const FVector& P) const override; virtual void Load(const FVector& P,const FVector& I,float Dt) override;
	void Relocate(const FVector& At,float InYaw); void Lay();   // stretched out on the ground, for pictures
	void SetState(int32 S){Emerge();To((ECe)S);}
	ECe St=Rest; float StT=0;
	int32 Bites=0,Flinches=0,Curls=0,Whips=0,Lost=0,Overlaps=0,Samples=0,StateMask=1,ActMask=0; double ErrSum=0; int32 ErrN=0; float Followed=0,MinTell=99; int32 Meals=0,Picks=0; bool bPaused=false;
	FVector HeadAt() const{return Hp;} float Length() const;
	enum{NSeg=21};
private:
	struct FPt{FVector P,N;float S;bool Under;}; TArray<FPt> Path;
	struct FCrumb{FVector P;float T;int32 Id;}; TArray<FCrumb> Crumbs; TArray<FVector> Log;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Segs; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Legs; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Ends;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Head; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Feelers; UPROPERTY() TObjectPtr<UStaticMeshComponent> Crack; UPROPERTY() TObjectPtr<UStaticMeshComponent> Drop;
	FVector Hp=FVector::ZeroVector,Hn=FVector::UpVector,Hf=FVector::ForwardVector,HomeAt=FVector::ZeroVector,Spot=FVector::ZeroVector,Vel=FVector::ZeroVector,Coil=FVector::ZeroVector;
	FVector SegAt[NSeg]; FVector SegN[NSeg]; float Roll[NSeg]={}; float RollV[NSeg]={}; bool Under[NSeg]={};
	TWeakObjectPtr<UPrimitiveComponent> Meal; float EatT=0,SnapT=0,Dist=0,Curled=0,Reared=0,Lunge=0,RestT=6,NextId=0,CrumbT=0,OverT=0,Cool=0,SunT=0,Shade=0,SunCool=0,PinT=0,Frost=0,SearchA=0,HitCool=0,FeelA=0,Climb=0,VibeCool=0;
	int32 Want=-1,Serial=0; bool bBound=false,bTelling=false,bAttacking=false;
	void To(ECe Next); void Crawl(const FVector& Dir,float Speed,float Dt); void Back(float Speed,float Dt); void Push(const FVector& At,const FVector& Up,bool bUnder=false); void Sample(float Back,FVector& At,FVector& Up,FVector& Fwd,bool& bUnder) const;
	void Pose(float Dt,AJelly* Jy); void Smell(float Dt,AJelly* Jy); void Think(float Dt,AJelly* Jy); void Bite(AJelly* Jy); void Done(bool bHarmed); float WetAt(const FVector& At) const; void Emerge();
};
