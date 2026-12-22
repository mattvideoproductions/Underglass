// Engine-neutral soft body: stable neo-Hookean XPBD (Macklin & Muller 2021), small substeps,
// per-vertex contact planes with friction and breakable adhesion anchors.
// Units: cm, kg, s. Stiffness in Pa (converted). No Unreal types so SolverLab can test it alone.
#pragma once
#include <vector>
#include <functional>
namespace Gel
{
struct V3
{
	float x=0,y=0,z=0; V3()=default; V3(float a,float b,float c):x(a),y(b),z(c){}
	V3 operator+(const V3&o)const{return{x+o.x,y+o.y,z+o.z};} V3 operator-(const V3&o)const{return{x-o.x,y-o.y,z-o.z};}
	V3 operator*(float s)const{return{x*s,y*s,z*s};} V3 operator-()const{return{-x,-y,-z};}
	V3& operator+=(const V3&o){x+=o.x;y+=o.y;z+=o.z;return*this;} V3& operator-=(const V3&o){x-=o.x;y-=o.y;z-=o.z;return*this;}
};
inline float Dot(const V3&a,const V3&b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V3 Cross(const V3&a,const V3&b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float Len(const V3&a); V3 Norm(const V3&a);

struct Contact               // refreshed by the host every step for each surface vertex
{
	bool Valid=false; V3 P,N,Vel;   // plane point, outward normal, surface velocity (cm/s)
	int Body=-1;                    // host id, used for reaction impulses; -1 = static
	float Mu=1.0f, Stick=1.0f;      // friction, stickiness multiplier of the surface
};
struct Anchor { bool On=false; V3 P,N; int Body=-1; float Age=0; };

struct Params
{
	float Radius=50, Mass=25, Gravity=980; float Load=0; // Load: held things, as a fraction of own mass
	float Young=2600, Bulk=17000;        // Pa; Bulk stays fixed when the body melts, so a puddle keeps its volume
	float Jiggle=6.6f;                  // 1/s decay of non-rigid motion (lower = wobblier)
	float Drag=0.05f;
	float Skin=1.0f;                    // contact offset (cm)
	float Stick=1.0f;                   // body stickiness: 0 slippery .. 1 base .. 1.7 E grip .. 3 honey
	float Wet=2.5f;                      // g pulling nearly-touching skin onto a surface; grows the contact patch
	float Friction=1.0f;
	float Rigid=0;                      // 0..1 pull toward the rigid rest pose (frost)
	float Tension=0;                    // 1/s, surface tension: evens out the melted sheet; volume is still held by Bulk
	float Scale=1;                      // size multiplier
	int   Substeps=10;
};
struct Drive
{
	V3 Dir;                             // desired travel direction, length 0..1, in the support plane
	V3 Up{0,0,1};
	float Speed=810, Accel=1000, Roll=1;// Roll scales the tread torque
};
class Solver
{
public:
	bool Load(const unsigned char* Data,size_t Bytes);
	void Reset(const V3& Center);
	void Step(float Dt);                // uses Contacts as given
	void Impulse(const V3& DeltaV);     // uniform velocity change
	void Rebase(const V3& Offset);
	void Skin(std::vector<V3>& OutPos,std::vector<V3>& OutNormal) const;
	void ReleaseAnchors(){for(auto&a:Anchors)a.On=false;}

	Params P; Drive D; V3 ExtraAccel;
	int NV=0,NS=0,NT=0,NC=0,NK=0,NKT=0,NF=0;     // verts, surface verts, tets, colours, skin verts, skin tris, sim faces
	std::vector<V3> Rest,X,Xp,V; std::vector<float> W,M;
	std::vector<int> Tet,ColorStart,Face,SkinTri; std::vector<int> SkRow,SkCol; std::vector<float> SkW;
	std::vector<Contact> Contacts; std::vector<Anchor> Anchors;
	std::vector<V3> Reaction;           // impulse given to the world by each surface vertex this step (kg cm/s)
	// state measured each step
	V3 Com,Vel,Omega; float Q[9]={1,0,0,0,1,0,0,0,1}; // body rotation (row major, polar of the deformation)
	float VolumeRatio=1,MaxStretch=1; int Touching=0,Anchored=0,Peeled=0; float HangForce=0; V3 SupportN;
	std::function<void(int,const std::function<void(int)>&)> Parallel; // optional; colour batches
private:
	struct TetR{float Dm[9];float Vol;}; std::vector<TetR> TR;
	void SolveTet(int t,float AlphaD,float AlphaH,float Gamma);
	void Measure(); void RigidDamp(float Dt); void PolarRotation();
	std::vector<int> NbRow,NbCol; std::vector<V3> Tmp; void Tension(float Dt);
	V3 RestCom; // the rigid pose turns about its own centre of mass, or it would push itself along
	float BuiltLoad=0,BuiltScale=0,BuiltRadius=0; void BuildRest();
};
// Signed distance grid of the skinned body, for the raymarched material.
struct Field { int N=40; V3 Min, Cell{1,1,1}; std::vector<float> D; std::function<void(int,const std::function<void(int)>&)> Parallel; void Build(const std::vector<V3>& P,const std::vector<V3>& N); };
}
