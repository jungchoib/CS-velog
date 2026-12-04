# [홈서버] 맥미니 24시간 서버 구축기 — 포트포워딩 없이 Tailscale + SSH 키로 안전하게 원격제어하기

- Link: https://velog.io/@jungchoi1/%ED%99%88%EC%84%9C%EB%B2%84-%EB%A7%A5%EB%AF%B8%EB%8B%88-24%EC%8B%9C%EA%B0%84-%EC%84%9C%EB%B2%84-%EA%B5%AC%EC%B6%95%EA%B8%B0-%ED%8F%AC%ED%8A%B8%ED%8F%AC%EC%9B%8C%EB%94%A9-%EC%97%86%EC%9D%B4-Tailscale-SSH-%ED%82%A4%EB%A1%9C-%EC%95%88%EC%A0%84%ED%95%98%EA%B2%8C-%EC%9B%90%EA%B2%A9%EC%A0%9C%EC%96%B4%ED%95%98%EA%B8%B0-6t8w585q
- Published: Thu, 03 Dec 2026 15:27:20 GMT

<h2 id="개요">개요</h2>
<p>개인 자동화 봇과 사이드 프로젝트를 24시간 돌리기 위해 맥미니(Mac mini)를 홈서버로 세팅했다. 목표는 두 가지였다.</p>
<ol>
<li>집 공유기 포트포워딩 없이, 외부(카페 등)에서도 <strong>오직 내 맥북으로만</strong> 맥미니를 안전하게 원격 제어할 것</li>
<li>만약 맥미니가 침해되더라도 <strong>맥미니 → 맥북 방향 역접속은 원천 차단</strong>할 것</li>
</ol>
<hr />
<h2 id="1차-방어-tailscale--단방향-acl">1차 방어: Tailscale + 단방향 ACL</h2>
<p>공유기 포트포워딩 + DDNS는 집 공인 IP와 포트를 인터넷 전체에 노출해야 해 포트 스캐닝과 무차별 대입 공격에 취약하다. 대신 WireGuard 기반 Mesh VPN인 <strong>Tailscale</strong>을 사용해 가상 사설망으로만 연결했다.</p>
<ul>
<li><strong>재부팅 대비</strong>: 맥미니의 <code>Launch at login</code> 옵션을 켜서 정전·업데이트 후에도 자동 연결되도록 설정했다.</li>
<li><strong>단방향 ACL</strong>: Tailscale 관리자 콘솔의 <code>JSON editor</code>에서 맥북 → 맥미니 방향만 허용(<code>accept</code>)하고 반대 방향은 기본 차단(<code>default deny</code>)으로 묶었다.</li>
</ul>
<pre><code class="language-json">{
  &quot;hosts&quot;: {
    &quot;macmini&quot;: &quot;100.x.x.1&quot;,
    &quot;macbook&quot;: &quot;100.x.x.2&quot;
  },
  &quot;acls&quot;: [
    {
      &quot;action&quot;: &quot;accept&quot;,
      &quot;src&quot;: [&quot;macbook&quot;],
      &quot;dst&quot;: [&quot;macmini:*&quot;]
    }
  ]
}</code></pre>
<blockquote>
<p><strong>Q. 맥미니 → 맥북을 막아두면 맥미니가 외부 인터넷(API, 패키지 설치)을 쓰는 것도 막히나요?</strong>
아니다. Tailscale ACL은 가상 사설망(<code>100.x.y.z</code>) 내부 트래픽만 제어하므로, 맥미니가 외부 인터넷으로 나가는 통신에는 전혀 영향을 주지 않는다.</p>
</blockquote>
<hr />
<h2 id="2차-방어-ssh-키-전용-인증--macos-usepam-우회-차단">2차 방어: SSH 키 전용 인증 &amp; macOS <code>UsePAM</code> 우회 차단</h2>
<p>Tailscale이 1차 문지기라면, SSH 개인키 인증은 2차 열쇠다. 맥북에서 <code>ed25519</code> 키를 생성해 맥미니의 <code>~/.ssh/authorized_keys</code>에 등록(<code>chmod 700 ~/.ssh</code>, <code>chmod 600 ~/.ssh/authorized_keys</code>)한 뒤 비밀번호 로그인을 껐다.</p>
<h3 id="트러블슈팅-passwordauthentication-no만-끄면-안-되는-이유-macos">트러블슈팅: <code>PasswordAuthentication no</code>만 끄면 안 되는 이유 (macOS)</h3>
<p>macOS 기본 설정(<code>/etc/ssh/sshd_config.d/100-macos.conf</code>)에는 <code>UsePAM yes</code>가 켜져 있어, <code>PasswordAuthentication no</code>만 설정하면 PAM을 통해 비밀번호 입력창이 우회해서 뜰 수 있다. 따라서 <code>KbdInteractiveAuthentication no</code>까지 함께 꺼야 완전히 차단된다.</p>
<pre><code class="language-bash">sudo tee /etc/ssh/sshd_config.d/99-no-password.conf &lt;&lt;'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
EOF
sudo sshd -t &amp;&amp; sudo launchctl kickstart -k system/com.openssh.sshd</code></pre>
<p>테스트는 맥북에서 일부러 키 인증을 끄고 접속해 <code>Permission denied (publickey).</code>가 뜨는지 확인했다.</p>
<pre><code class="language-bash">ssh -o PubkeyAuthentication=no &lt;macmini_user&gt;@100.x.x.1</code></pre>
<blockquote>
<p><strong>Q. macOS 원격 로그인 허용 목록에서 <code>Administrators</code> 그룹 vs 개인 계정만 허용하는 건 무슨 차이인가요?</strong>
현재 계정이 이미 관리자라면 당장 접속 가능한 범위는 같지만, 추후 맥미니에 다른 관리자 계정을 추가할 때 <code>Administrators</code> 그룹이 허용돼 있으면 그 계정까지 자동으로 원격 접속이 열린다. 개인 계정 하나만 지정해 두는 것이 최소 권한 원칙에 맞다.</p>
</blockquote>
<hr />
<h2 id="원격-제어--파일-전송-세팅-qa-정리">원격 제어 &amp; 파일 전송 세팅 (Q&amp;A 정리)</h2>
<h3 id="1-sshconfig-단축-등록과-계정-불일치-트러블슈팅">1. <code>~/.ssh/config</code> 단축 등록과 계정 불일치 트러블슈팅</h3>
<p>처음 <code>ssh macmini</code>로 접속했을 때 맥북의 로컬 사용자 이름으로 접속을 시도해 <code>Permission denied (publickey)</code>가 발생했다. <code>~/.ssh/config</code>에 맥미니의 <code>User</code>와 <code>IdentityFile</code>을 명시해 해결했다.</p>
<pre><code class="language-sshconfig">Host macmini
  HostName 100.x.x.1
  User &lt;macmini_user&gt;
  IdentityFile ~/.ssh/id_ed25519
  ServerAliveInterval 60</code></pre>
<h3 id="2-gui화면-공유-제어와-ssh--l-터널링의-원리">2. GUI(화면 공유) 제어와 <code>ssh -L</code> 터널링의 원리</h3>
<blockquote>
<p><strong>Q. 22번(SSH) 포트 하나만 여는 게 제일 안전한 것 아닌가요?</strong>
맞다. <code>화면 공유(5900번)</code>를 켜두면 외부 인터넷은 Tailscale ACL이 막아주더라도, 같은 집 와이파이 내부에서는 5900번 포트가 열려 있게 된다. 따라서 평소에는 화면 공유를 꺼두고 22번(SSH + VS Code Remote-SSH)만 쓰는 것이 가장 안전하다.</p>
</blockquote>
<p>정말 GUI 화면이 필요할 때는 아래처럼 <strong>SSH 로컬 포트 포워딩(터널링)</strong> 을 통해 이미 잠긴 22번 문 안으로 5900번 트래픽을 태워 보낼 수 있다.</p>
<pre><code class="language-bash"># 맥북 터미널에서 SSH 암호화 터널 열기
ssh -L 5901:localhost:5900 -N macmini</code></pre>
<p>이후 맥북 Finder에서 <code>Cmd + K</code>를 눌러 <code>vnc://localhost:5901</code>로 접속하면, SSH 키 인증을 통과한 터널 내부로만 VNC 화면이 연결된다.</p>
<h3 id="3-파일-전송scp-vs-rsync">3. 파일 전송(<code>scp</code> vs <code>rsync</code>)</h3>
<blockquote>
<p><strong>Q. <code>scp</code>나 <code>rsync</code>를 쓸 때도 <code>ssh -L</code> 터널을 먼저 켜야 하나요?</strong>
아니다. <code>ssh -L</code>은 SSH가 아닌 프로토콜(VNC 5900번)을 태우기 위한 터널이고, <code>scp</code>·<code>rsync</code>는 원래부터 SSH(22번)를 직접 사용한다. 단, <code>100.x.x.1</code> 주소를 쓰므로 <strong>양쪽 기기에 Tailscale이 켜져 있어야</strong> 한다.</p>
</blockquote>
<ul>
<li><strong>단건 파일 복사</strong>: <code>scp file.txt macmini:~/Desktop/</code></li>
<li><strong>폴더 미러링 동기화</strong>: 민감한 폴더를 제외하고 바뀐 파일만 전송하기 위해 <code>rsync</code>를 사용했다.<pre><code class="language-bash">rsync -avz --delete ~/source/wiki/ macmini:~/target/wiki/</code></pre>
<ul>
<li><code>-a</code>: 하위 폴더·권한·수정 시간 보존</li>
<li><code>-v</code>: 전송 내역 출력</li>
<li><code>-z</code>: 전송 중 압축</li>
<li><code>--delete</code>: 원본에서 삭제된 파일을 목적지에서도 삭제</li>
</ul>
</li>
</ul>
