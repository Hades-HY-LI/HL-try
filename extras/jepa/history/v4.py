from numpy import*
def play(C,m,Z,G,A,*_):
 Z(165,t=24);x=C();p=pi/2
 r=lambda u,k=4:angle((3-k)*sum((u-u.mean())**k))/k
 def d(t,z,g=5,j=12,h=125,b=0):
  Z(z);G(g);Z(h);m(t,h,0,g,b);Z(z+4 if b==0 else 220);G(j);Z(h)
 if x(30).c:
  for i in range(4):
   for _ in 0,1:
    u=C()(30).y(1).p
    v=sorted(split(u,where(diff(u.real)>4)[0]+1),key=len)[0]
    m(v.mean(),125,r(v)-p,18)
   d(x(0).c+49*i-73.5,15,13,18)
 elif x(54).c:
  u=x(54);c=u.c;a=r(u.p)
  m(c,112,a+p,34,0,c,86,a,34,p);Z(-67,1);G(25);A(a);G(34)
 elif x(16).c:
  u=x(16)[:0];m(u.c,110,r(u.p,2),12);d(x(233).c,8,5,12,350,-p)
 else:
  c=x(4).c
  for i in -1,1:
   u=x(31).y(i);m(u.c,125,r(u.p),12);d(c+13*i,25)
  m(c+67j,95,0,6);m(c+57j,56);m(c,46);Z(99)
