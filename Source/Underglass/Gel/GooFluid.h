#pragma once
// Thick sticky liquid for splats, strands and drips. Engine-neutral, like the soft body.
// Double-density particles: too close pushes apart, too thin pulls together, which gives webs, necks and beads without extra rules.
#include "GelSolver.h"
#include <vector>
#include <functional>
#include <cstdint>
namespace Gel
{
struct GooDot
{
	V3 X,V,Xp; float R=3.2f;      // R: half the rest spacing, the visual size
	V3 N,CP,CV; int Body=-1;       // surface it lies on: normal, point, velocity of that surface, body id
	float Age=0,Life=18,Still=0,Dry=0,Slick=0; bool On=false,Asleep=false,Held=false,Hide=false; int Hold=-1; // Held: carried by the owner this step
	V3 LP,LN; float Rho=0,Near=0; int Seen=0;
};
struct GooBond { int A=-1,B=-1; float Rest=6,Max=40,Age=0,Len=6,W=2; }; // a stretched thread between two dots
struct GooHit { bool Hit=false; V3 P,N,Vel; int Body=-1; float Slick=0; };
class GooFluid
{
public:
	float Gap=6.0f, H=13.0f;       // rest spacing, reach of the forces
	float K=5200, KNear=15000, Rho0=5.2f, Thick=.30f, Gravity=980, Grip=105, Cling=3900;
	std::vector<GooDot> D; std::vector<GooBond> Bonds; int MaxBonds=180; int Max=3200; float Ms=0;
	std::function<void(int,const std::function<void(int)>&)> Parallel;
	/** Sweep from A to B, or a look along -N when Settle is true. */
	std::function<GooHit(const V3& A,const V3& B,bool Settle)> Cast;
	int Add(const V3& X,const V3& V,float R,float Life);
	void Step(float Dt); void Wake(const V3& P,float R); int Awake() const;
private:
	std::vector<int> Head,Next,Start,List; std::vector<V3> Dx,Dv; void Neighbours(); void Threads(float Dt); std::vector<unsigned char> NB; int Tick=0;
	int Key(int x,int y,int z) const{return (unsigned(x)*73856093u^unsigned(y)*19349663u^unsigned(z)*83492791u)&(unsigned(Head.size())-1);}
};
/** Turns the dots into one smooth skin. Only the blocks that changed are rebuilt. */
struct GooSkin
{
	float Cell=3.0f, Level=.42f; std::vector<V3> P,N; std::vector<float> T,A; std::vector<int> I; // T thickness in cm of gel, A age 0..1
	std::function<void(int,const std::function<void(int)>&)> Parallel;
	bool Build(const GooFluid& F); // false when nothing moved
	int Blocks=0,Built=0;
private:
	struct Block{int x,y,z;uint64_t Sig=0;bool Live=false;std::vector<int> Dots;std::vector<V3> P,N;std::vector<float> T,A;std::vector<int> I;}; std::vector<Block> B; size_t LastTotal=0; void Fill(Block&,const GooFluid&);
};
}
