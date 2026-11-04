# 시안 만들기와 고른 시안 반영하기

표현 방식을 묻는 질문이나 여러 장을 다시 짜는 요청에 쓴다. 원본 덱은 발표자가 시안 하나를 고를 때까지 건드리지 않는다. 아래 명령은 모두 발표 폴더(`talks/<폴더>/`) 안에서 돌린다.

## 1. 복사

- 덱 폴더 안 `.drafts/<이름>/`에 `base`와 시안마다 폴더를 하나씩 둔다. `base`는 지금 원본 그대로다. 비교 그림의 "현재" 열이 되고, 나중에 원본에 얹을 diff의 기준이 된다.

  ```bash
  D=.drafts/<이름>
  for v in base A B; do
    rsync -a --exclude '.backup-*' --exclude '.drafts' --exclude audit --exclude dist --exclude node_modules \
          --exclude build/__pycache__ ./ "$D/$v/"
    ln -s "$(cd node_modules && pwd -P)" "$D/$v/node_modules"
  done
  ```

- 복사 직후 원본과 `base`의 `build/deck.py`, `notes.md` md5가 같은지 본다. 반영할 때 그사이 원본이 바뀌었는지 이 값으로 안다.
- 시안 B는 `base`에서 만든다. 시안 A 폴더를 복사하면 A의 변경이 B에 섞인다.

## 2. 시안 구현

- 시안의 `build/deck.py`, `notes.md`는 고칠 곳만 치환한다. 치환마다 원문이 정확히 한 번 나오는지 확인한다.
- 다시 짠 장은 대본과 `▶` 단서를 지우고 `---` 아래 메모만 남긴다. 뺀 장의 `## sceneId` 절은 지운다.
- 새 장의 주석과 메모에는 발표자의 요청 원문과 원전 쪽수를 적는다. 원전에 없는 식, 계산, 해석은 그렇다고 적는다.

## 3. 빌드와 확인

- 시안마다 그 폴더에서 `./build.sh`를 돌린다.
- hold마다 찍는다: `node build/harness/hold-shots.mjs <시안>/dist/<덱>.html .drafts/<이름>/shots/<시안> <sceneId> ...`. 파일 이름은 `<화면 번호>-<sceneId>-h<k>.png`다.
- 필요하면 시안마다 `./check.sh`로 audit를 돌린다. audit는 각 장의 마지막 hold만 센다.

## 4. 비교 그림

- `build/py build/harness/draft-compare.py spec.json`이 마지막 화면 비교(`compare-final.png`)와 시안별 클릭 순서 띠(`steps-<시안>.png`)를 만든다. spec 형식은 스크립트 첫 주석에 있다.
- 시안끼리 장 수가 다르면 행을 화면 번호가 아니라 이야기 속 역할로 잡는다. 그 역할의 장이 없는 칸은 "뺌", "위 장에 합침" 같은 회색 칸으로 둔다.
- 발표자에게 비교 그림 경로를 주고, 시안마다 바뀌는 것, 추천과 이유, 원전에 없는 식이나 계산, 장 수가 바뀌면 뒤 쪽번호가 당겨진다는 것을 짧게 말한다.

## 5. 고른 시안 반영

1. 원본의 `build/deck.py`, `notes.md`, `outline.md`, `README.md` md5를 `base`와 비교한다. 다르면 그사이 원본이 바뀐 것이다. `diff -u base/<파일> <원본 파일>`로 겹치는지 본다.
2. 원본에 백업을 뜬다(`.backup-<날짜>-<이름>/`).
3. 시안 파일을 원본에 복사하지 않는다. `base`에서 시안으로 가는 diff만 얹는다.

   ```bash
   diff -u .drafts/<이름>/base/build/deck.py .drafts/<이름>/B/build/deck.py > .drafts/<이름>/deck.patch
   patch --dry-run build/deck.py < .drafts/<이름>/deck.patch && patch build/deck.py < .drafts/<이름>/deck.patch
   ```

   `notes.md`도 같은 방법으로 얹는다. patch가 남긴 `*.orig`는 지운다.
4. 주석과 메모의 "시안 B" 표기를 결정 기록으로 바꾼다(날짜, 고른 시안).
5. 장 하나를 고칠 때 함께 바꾸는 네 곳(`deck.py`, `notes.md`, `outline.md`, `README.md`)을 마친다.
6. 원본에서 `./build.sh`, `./check.sh`를 돌리고 바뀐 장의 `audit/slide-NN.png`를 본다. 끝나면 `.drafts/<이름>/`를 지워도 된다.
