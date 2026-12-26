"""동결본 무결성 검증. 사용: python3 -I verify_frozen.py   (종료코드 0=정상, 1=변조/손상)"""
import hashlib,json,os,sys
here=os.path.dirname(os.path.abspath(__file__)); root=os.path.dirname(os.path.dirname(here))
m=json.load(open(os.path.join(here,'MANIFEST.json'),encoding='utf-8')); bad=0
for f in m['files'][:2]:   # 동결본·구버전만 변하면 안 되는 파일. 운영 파일은 확장 개발 중 바뀔 수 있어 정보로만 표시
    p=os.path.join(root,f['path']); h=hashlib.sha256(open(p,'rb').read()).hexdigest()
    ok=(h==f['sha256']); bad+=not ok; print(('OK  ' if ok else 'NG  ')+f['path'])
prod=m['files'][2]; p=os.path.join(root,prod['path'])
if os.path.exists(p):
    same=hashlib.sha256(open(p,'rb').read()).hexdigest()==prod['sha256']
    print('운영 파일: '+('동결 시점과 동일(미변경)' if same else '동결 시점과 다름(확장 개발로 변경됨 — 정상일 수 있음)'))
print('결과:','정상' if not bad else '동결본이 변경되었습니다'); sys.exit(1 if bad else 0)
