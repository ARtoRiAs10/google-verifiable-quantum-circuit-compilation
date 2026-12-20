#include <bits/stdc++.h>
using namespace std;
using u64=uint64_t;
struct Gate{string op;int a[3]={-1,-1,-1};int na=0;int cond=-1;};
int main(int argc,char**argv){
 string path=argv[1]; int W=atoi(argv[2]); int nq=36, nb=2407; long long NX=3133452;
 ifstream f(path); string line; vector<Gate> gates;
 while(getline(f,line)){
  if(line.empty()) continue; if(line.rfind("APPEND",0)==0||line.rfind("REGISTER",0)==0) continue;
  stringstream ss(line); string op; if(!(ss>>op)) continue;
  Gate g; g.op=op; string tok; string lastb;
  while(ss>>tok){
   if(tok=="if"){ string b; ss>>b; g.cond=stoi(b.substr(1)); lastb=b; }
   else if((tok[0]=='q'||tok[0]=='b') && g.na<3){ g.a[g.na++]=stoi(tok.substr(1)); }
  }
  if(op=="PUSH_CONDITION" && g.na==0 && g.cond>=0) g.a[g.na++]=g.cond;
  gates.push_back(g);
 }
 cerr<<"gates "<<gates.size()<<"\n";
 vector<vector<u64>> q(nq, vector<u64>(W,0));
 vector<vector<u64>> b(nb, vector<u64>(W,0));
 // init q0..21 bits of x=1..NX
 for(long long x=1;x<=NX;x++){
  int w=(x-1)>>6,j=(x-1)&63; u64 bit=1ULL<<j;
  for(int k=0;k<22;k++) if((x>>k)&1) q[k][w]|=bit;
 }
 // stack masks
 int MAXSP=256; vector<vector<u64>> stack(MAXSP, vector<u64>(W,~0ULL)); int sp=0;
 // mask last word to valid NX bits
 int rem=NX-1; int lastw=rem>>6, lastb=(rem&63)+1; u64 lastmask = lastb==64?~0ULL:((1ULL<<lastb)-1);
 stack[0][lastw]&=lastmask;
 vector<u64> act(W,0);
 vector<u64> nact(gates.size(),0), fire(gates.size(),0), implied(gates.size(),0), ctl1(gates.size(),0), ctl2(gates.size(),0);
 vector<vector<int>> rareX(gates.size());
 mt19937_64 rng(7);
 long long tof_active=0;
 for(size_t gi=0;gi<gates.size();gi++){
  Gate &g=gates[gi];
  vector<u64> &top=stack[sp];
  for(int w=0;w<W;w++){ act[w]=top[w]; if(g.cond>=0) act[w]&=b[g.cond][w]; }
  auto &op=g.op;
  if(op=="PUSH_CONDITION"){ // arg a[0] is bit
   int c=g.a[0]; sp++; if(sp>=MAXSP){cerr<<"sp overflow\n";return 1;}
   for(int w=0;w<W;w++) stack[sp][w]=top[w]&b[c][w];
  } else if(op=="POP_CONDITION"){ if(sp>0) sp--; }
  else if(op=="X"){ auto &t=q[g.a[0]]; for(int w=0;w<W;w++) t[w]^=act[w]; }
  else if(op=="CX"){ auto &c=q[g.a[0]],&t=q[g.a[1]]; for(int w=0;w<W;w++) t[w]^=act[w]&c[w]; }
  else if(op=="SWAP"){ auto &x=q[g.a[0]],&y=q[g.a[1]]; for(int w=0;w<W;w++){u64 d=act[w]&(x[w]^y[w]); x[w]^=d; y[w]^=d;} }
  else if(op=="CCX"){ auto &c1=q[g.a[0]],&c2=q[g.a[1]],&t=q[g.a[2]];
   unsigned long long nactg=0,fg=0,c1only=0,c2only=0;
   for(int w=0;w<W;w++){ u64 a=act[w]; if(!a) continue; u64 a1=a&c1[w], a2=a&c2[w]; nactg+=__builtin_popcountll(a); fg+=__builtin_popcountll(a1&a2); c1only+=__builtin_popcountll(a1&~a2); c2only+=__builtin_popcountll(a2&~a1); t[w]^=a1&a2; }
   nact[gi]=nactg; fire[gi]=fg; ctl1[gi]=c1only; ctl2[gi]=c2only; if(nactg) tof_active+=fg; else tof_active+=0;
   if(fg>0 && fg<=300){ for(int w=0; w<W; w++){ u64 z=act[w]&c1[w]&c2[w]; while(z){ int j=__builtin_ctzll(z); long long xx=(long long)w*64+j+1; if(xx<=NX) rareX[gi].push_back((int)xx); z&=z-1; } } }
  } else if(op=="CCZ"||op=="CSWAP"){ // count only for audit
   auto &c1=q[g.a[0]],&c2=q[g.a[1]];
   unsigned long long nactg=0,fg=0;
   for(int w=0;w<W;w++){ u64 a=act[w]; if(!a) continue; u64 a1=a&c1[w],a2=a&c2[w]; nactg+=__builtin_popcountll(a); fg+=__builtin_popcountll(a1&a2); if(op=="CSWAP"){ } }
   nact[gi]=nactg; fire[gi]=fg;
  } else if(op=="HMR"){
   auto &t=q[g.a[0]]; int bj=g.a[1];
   for(int w=0;w<W;w++){ u64 a=act[w]; if(!a) continue; u64 r=rng(); b[bj][w]=(b[bj][w]&~a)|(r&a); t[w]&=~a; }
  } else if(op=="R"){ auto &t=q[g.a[0]]; for(int w=0;w<W;w++) t[w]&=~act[w]; }
  else if(op=="BIT_INVERT"){ auto &t=b[g.a[0]]; for(int w=0;w<W;w++) t[w]^=act[w]; }
  else if(op=="BIT_STORE0"){ auto &t=b[g.a[0]]; for(int w=0;w<W;w++) t[w]&=~act[w]; }
  else if(op=="BIT_STORE1"){ auto &t=b[g.a[0]]; for(int w=0;w<W;w++) t[w]|=act[w]; }
  // ignore Z,CZ,NEG,Z_POW
 }

 if(argc>3 && string(argv[3])=="check"){
  long long restore_err=0,dirty=0;
  for(int k=0;k<22;k++){
   for(int w=0;w<W;w++){
    u64 expected=0;
    long long base=(long long)w*64;
    for(int j=0;j<64;j++){ long long x=base+j+1; if(x>NX) break; if((x>>k)&1) expected|=1ULL<<j; }
    restore_err+=__builtin_popcountll(q[k][w]^expected);
   }
  }
  for(int k=22;k<nq;k++) for(int w=0;w<W;w++) dirty+=__builtin_popcountll(q[k][w]);
  cout<<"RESTORE_ERR "<<restore_err<<" DIRTY "<<dirty<<"\n";
  return 0;
 }
 unsigned long long total=0; int cnt=0;
 cerr<<"tof_active_fire "<<tof_active<<"\n";
 cout<<"gate_idx,op,a,b,t,n_active,fire,c1_only,c2_only\n";
 for(size_t i=0;i<gates.size();i++){
  if(gates[i].op=="CCX"||gates[i].op=="CCZ"||gates[i].op=="CSWAP"){
   auto &g=gates[i];
   cout<<i<<","<<g.op;
   for(int j=0;j<3;j++) cout<<","<<g.a[j];
   cout<<","<<nact[i]<<","<<fire[i]<<","<<ctl1[i]<<","<<ctl2[i]<<"\n";
  }
 }
 ofstream rf("/tmp/inv_rare.txt"); for(size_t i=0;i<gates.size();i++){ if(!rareX[i].empty()){ rf<<i; for(int xx:rareX[i]) rf<<","<<xx; rf<<"\n"; } }
 return 0;
}
