#pragma once
#include "Subsystems/WorldSubsystem.h"
#include "Bot.generated.h"
/** Plays the game from a text script through the real key and mouse path, logs telemetry, and records video. */
UCLASS() class UNDERGLASS_API UBot : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual bool ShouldCreateSubsystem(UObject* O) const override; virtual void OnWorldBeginPlay(UWorld& W) override; virtual void Tick(float Dt) override; virtual void Deinitialize() override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UBot,STATGROUP_Tickables); }
	/** Other files register their own script words and readings here, so nobody has to edit this class. Use FBotWord / FBotRead below. */
	static TMap<FString,TFunction<void(UWorld*,const TArray<FString>&)>>& Words();
	static TMap<FString,TFunction<double(const UWorld*)>>& Reads();
	static bool Active(); static bool Saves; /* the script tests saving, in a file of its own */ static int32 Keep; static int32 KeepF; static int32 KeepP; virtual bool IsTickableWhenPaused() const override{return true;}
private:
	struct FLine{FString C;TArray<FString> A;}; TArray<FLine> Lines; int32 At=0; float Wait=0,T=0,GotoT=0; TSet<FKey> Down; FString Out,Mark; FILE* Pipe=nullptr; FString Shot; TArray<FString> Csv; FDelegateHandle H; bool bWantFrame=false; int32 Warm=0;
	FVector2D LookLeft=FVector2D::ZeroVector; float LookTime=0; FVector Goal; bool bGoto=false; int32 Fails=0;
	void Key(FKey K,bool D); void Mouse(double X,double Y); TArray<float> Pf[6]; double PfT=0; bool bPerf=false; FVector PinP=FVector::ZeroVector; float PinT=-1; bool bBait=false,bUI=false; FLine Ex; float ExT=0; int32 Passes=0; double Value(const FString& K) const; void Run(const FLine& L); void OnShot(int32 W,int32 H,const TArray<FColor>& C); void StopRec();
};
struct FBotWord{FBotWord(const TCHAR*N,TFunction<void(UWorld*,const TArray<FString>&)> F){UBot::Words().Add(N,F);}};
struct FBotRead{FBotRead(const TCHAR*N,TFunction<double(const UWorld*)> F){UBot::Reads().Add(N,F);}};
