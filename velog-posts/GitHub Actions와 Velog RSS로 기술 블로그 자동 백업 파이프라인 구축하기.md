# GitHub Actions와 Velog RSS로 기술 블로그 자동 백업 파이프라인 구축하기

- Link: https://velog.io/@jungchoi1/GitHub-Actions%EC%99%80-Velog-RSS%EB%A1%9C-%EA%B8%B0%EC%88%A0-%EB%B8%94%EB%A1%9C%EA%B7%B8-%EC%9E%90%EB%8F%99-%EB%B0%B1%EC%97%85-%ED%8C%8C%EC%9D%B4%ED%94%84%EB%9D%BC%EC%9D%B8-%EA%B5%AC%EC%B6%95%ED%95%98%EA%B8%B0
- Published: Thu, 03 Dec 2026 10:39:06 GMT

<h2 id="개요">개요</h2>
<p>Velog에 작성한 CS 및 기술 포스트를 GitHub 레포지토리(<code>CS-velog</code>)에 마크다운(<code>.md</code>) 형태로 자동 백업하고 버전 관리하기 위해 GitHub Actions 기반 동기화 파이프라인을 구축했다.</p>
<hr />
<h2 id="왜-rss-방식을-사용했는가">왜 RSS 방식을 사용했는가?</h2>
<p>사람이 보는 블로그 웹페이지는 HTML과 스타일 코드가 섞여 있어 본문만 깔끔하게 추출하기 어렵다. 반면 <strong>RSS(Really Simple Syndication)</strong> 는 글 제목, 링크, 발행일, 본문 데이터만 정형화된 XML 형태로 제공하는 피드다.</p>
<p>Velog는 아래 주소로 공개 RSS 피드를 제공한다.</p>
<pre><code class="language-text">https://v2.velog.io/rss/@&lt;본인_벨로그_아이디&gt;</code></pre>
<blockquote>
<p><strong>보안 참고</strong>: 인증 없이 조회되는 공개 RSS 피드를 사용하므로, <strong>비공개 글은 포함되지 않고 전체 공개 글만</strong> 안전하게 동기화된다.</p>
</blockquote>
<hr />
<h2 id="전체-동작-구조">전체 동작 구조</h2>
<ol>
<li><strong>GitHub Actions 스케줄러(<code>cron</code>)</strong> 가 주기적으로 실행된다. (필요 시 <code>workflow_dispatch</code>로 수동 실행 가능)</li>
<li>Python 스크립트(<code>sync_velog.py</code>)가 Velog RSS를 파싱해 <code>velog-posts/&lt;글제목&gt;.md</code>로 저장한다.</li>
<li><strong>새 글이 추가되거나 기존 글이 수정된 경우에만</strong> 변경된 글 제목을 커밋 메시지에 담아 <code>main</code> 브랜치에 푸시한다.</li>
</ol>
<hr />
<h2 id="구현-코드">구현 코드</h2>
<h3 id="1-scriptssync_velogpy">1. <code>scripts/sync_velog.py</code></h3>
<p><code>feedparser</code>로 RSS 피드를 읽어와 각 포스트를 마크다운 파일로 저장한다. 기존 파일이 있더라도 덮어쓰기 때문에, 글을 수정했을 때도 변경사항이 자연스럽게 감지된다.</p>
<pre><code class="language-python">import os
import re
import feedparser

VELOG_ID = &quot;jungchoi1&quot;
RSS_URL = f&quot;https://v2.velog.io/rss/@{VELOG_ID}&quot;
POSTS_DIR = &quot;velog-posts&quot;

os.makedirs(POSTS_DIR, exist_ok=True)
feed = feedparser.parse(RSS_URL)

for entry in feed.entries:
    safe_title = re.sub(r'[\\/:*?&quot;&lt;&gt;|]', &quot;_&quot;, entry.title).strip()
    file_path = os.path.join(POSTS_DIR, f&quot;{safe_title}.md&quot;)

    content = (
        f&quot;# {entry.title}\n\n&quot;
        f&quot;- Link: {entry.link}\n&quot;
        f&quot;- Published: {getattr(entry, 'published', '')}\n\n&quot;
        f&quot;{getattr(entry, 'summary', '')}\n&quot;
    )

    with open(file_path, &quot;w&quot;, encoding=&quot;utf-8&quot;) as f:
        f.write(content)

print(f&quot;Synced {len(feed.entries)} posts.&quot;)</code></pre>
<h3 id="2-githubworkflowsvelogyml">2. <code>.github/workflows/velog.yml</code></h3>
<pre><code class="language-yaml">name: Sync Velog Posts

on:
  workflow_dispatch:
  schedule:
    - cron: '0 */3 * * *'
    - cron: '50 14 * * *'

permissions:
  contents: write

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: pip install feedparser

      - name: Run sync script
        run: python scripts/sync_velog.py

      - name: Commit and push if changed
        run: |
          git config user.name &quot;jungchoib&quot;
          git config user.email &quot;jungchoi1@naver.com&quot;
          git add -A
          if ! git diff --cached --quiet; then
            TITLES=$(git -c core.quotepath=false diff --cached --name-only -- velog-posts/ | sed 's|^velog-posts/||; s|\.md$||' | paste -sd ', ' -)
            git commit -m &quot;docs: sync ${TITLES:-velog posts}&quot;
            git push
          fi</code></pre>
<hr />
<h2 id="구축하며-챙긴-디테일">구축하며 챙긴 디테일</h2>
<ol>
<li><strong>별도 PAT 없이 <code>GITHUB_TOKEN</code> 최소 권한 사용</strong><ul>
<li>Personal Access Token(PAT)을 별도로 발급·관리하는 대신 <code>permissions: contents: write</code>만 선언해 기본 <code>GITHUB_TOKEN</code>으로 안전하게 푸시하도록 구성했다.</li>
</ul>
</li>
<li><strong>한글 파일명 커밋 메시지 깨짐 방지 (<code>core.quotepath=false</code>)</strong><ul>
<li>Git 기본 설정에서는 한글 파일명이 <code>\355\231...</code> 형태의 8진수로 이스케이프되어 커밋 메시지가 깨질 수 있다. <code>git -c core.quotepath=false</code> 옵션을 추가해 한글 글 제목이 그대로 커밋 메시지에 들어가도록 처리했다.</li>
</ul>
</li>
<li><strong>변경사항이 있을 때만 커밋 (<code>git diff --cached --quiet</code>)</strong><ul>
<li>글 개수만큼 매번 커밋이 쌓이는 것이 아니라, 새 글 추가 또는 기존 글 수정으로 실제 diff가 발생했을 때만 하나의 커밋으로 묶어 반영한다.</li>
</ul>
</li>
<li><strong>커밋 작성자 이메일 매핑</strong><ul>
<li>GitHub 계정에 등록·인증된 이메일과 <code>git config user.email</code>을 일치시켜 커밋 이력이 본인 계정으로 정상 귀속되게 설정했다.</li>
</ul>
</li>
<li><strong>현재 방식의 한계 (시리즈 정보)</strong><ul>
<li>Velog RSS 피드에는 시리즈(Series) 메타데이터가 포함되지 않으므로, 본문 수정 없이 시리즈 분류만 바꾼 경우에는 동기화 대상에서 제외된다. 추후 필요해지면 Velog GraphQL API를 연동해 확장할 수 있다.</li>
</ul>
</li>
</ol>
