"""ISPC cannot use a variable inside the declaration list that declares it: 'float a=1,b=a;' -> 'float a=1;float b=a;'."""
import re,sys
def conv(s):
    out=[];i=0;depth=0;n=len(s);rx=re.compile(r'(?:uniform\s+)?(?:static\s+const\s+)?(?:float|int|f3|bool|unsigned int)\s+(?=[A-Za-z_])')
    while i<n:
        c=s[i]
        if s.startswith('//',i):
            j=s.find('\n',i); j=n if j<0 else j; out.append(s[i:j]); i=j; continue
        if c in '([': depth+=1
        if c in ')]': depth-=1
        prev=s[i-1] if i else '\n'
        if depth==0 and not (prev.isalnum() or prev=='_'):
            m=rx.match(s,i)
            if m:
                ty=m.group(0);j=m.end();d=0;parts=[];st=j;ok=True
                while True:
                    ch=s[j]
                    if ch in '([{': d+=1
                    elif ch in ')]}': d-=1
                    elif ch==',' and d==0: parts.append(s[st:j]);st=j+1
                    elif ch==';' and d==0: parts.append(s[st:j]);break
                    if d<0 or (ch=='{' and d==1 and '=' not in s[st:j]): ok=False;break   # a function body or a struct
                    j+=1
                if ok and len(parts)>1:
                    out.append(''.join(ty+p.strip()+';' for p in parts)); i=j+1; continue
        out.append(c); i+=1
    return ''.join(out)
if __name__=='__main__': open(sys.argv[2],'w').write(conv(open(sys.argv[1]).read()))
