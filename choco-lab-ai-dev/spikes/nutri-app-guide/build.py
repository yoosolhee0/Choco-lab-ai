# nutri-app 조립 스크립트: nutri-lab(읽기 전용)에서 검증된 순수 함수만 줄 단위로 가져와 새 파일을 만든다(nutri-lab는 수정하지 않음).
import sys,re
N=int(sys.argv[1]) if len(sys.argv)>1 else 10
L=open('../nutri-lab/index.html',encoding='utf-8').read().split('\n')
def rng(a,b): return '\n'.join(L[a-1:b])
ext=[rng(94,96),rng(107,108),rng(117,129),rng(155,176),rng(183,190),rng(193,237),rng(375,379)]
common=open('src/common.js',encoding='utf-8').read()
parts=[open(f'src/part{i}.js',encoding='utf-8').read() for i in range(1,N+1)]
head=open('src/head.html',encoding='utf-8').read()
js=common+'\n/* ===== nutri-lab에서 가져온 검증된 함수(변경 없음) ===== */\n'+'\n'.join(ext)+'\n'+'\n'.join(parts)
css=open('src/style.css',encoding='utf-8').read()
open('index.html','w',encoding='utf-8').write(head.replace('/*CSS*/',css).replace('/*JS*/',js.replace('</script>','<\\/script>')))
import os
lib=''.join(open('lib/'+f,encoding='utf-8').read()+'\n' for f in sorted(os.listdir('lib')) if f.endswith('.min.js')).replace('</script>','<\\/script>')
html=open('index.html',encoding='utf-8').read().replace('/*LIB*/',lib);open('index.html','w',encoding='utf-8').write(html)
print('built stage',N,len(js))
