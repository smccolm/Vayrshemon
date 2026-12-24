from session import *
for n in sys.argv[1:] or editions:
    v=wavfile.read(sub(n)/'v.wav')[1].mean(axis=1)
    p=(v[:len(v)//441*441].reshape(-1,441)**2).mean(axis=1)
    db=10*np.log10(p+1e-12)
    print(n)
    for i in range(0,len(p),1000):
        print('%3d'% (i//100), ' '.join(''.join(' .-+=ox@'[min(7,max(0,int((float(np.mean(db[k:k+10]))+47)/4.6)))] for k in range(j,min(j+100,len(p)),10)) for j in range(i,min(i+1000,len(p)),100)))
