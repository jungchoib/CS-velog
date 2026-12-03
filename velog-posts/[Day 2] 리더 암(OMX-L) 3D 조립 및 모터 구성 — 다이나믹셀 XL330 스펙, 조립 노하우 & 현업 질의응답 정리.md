# [Day 2] 리더 암(OMX-L) 3D 조립 및 모터 구성 — 다이나믹셀 XL330 스펙, 조립 노하우 & 현업 질의응답 정리

- Link: https://velog.io/@jungchoi1/Day-2-%EB%A6%AC%EB%8D%94-%EC%95%94OMX-L-3D-%EC%A1%B0%EB%A6%BD-%EB%B0%8F-%EB%AA%A8%ED%84%B0-%EA%B5%AC%EC%84%B1-%EB%8B%A4%EC%9D%B4%EB%82%98%EB%AF%B9%EC%85%80-XL330-%EC%8A%A4%ED%8E%99-%EC%A1%B0%EB%A6%BD-%EB%85%B8%ED%95%98%EC%9A%B0-%ED%98%84%EC%97%85-%EC%A7%88%EC%9D%98%EC%9D%91%EB%8B%B5-%EC%A0%95%EB%A6%AC
- Published: Wed, 04 Nov 2026 00:19:05 GMT

<blockquote>
<p><strong>교육 일자</strong>: 2026.11.03 (화요일, 8H)<br /><strong>핵심 키워드</strong>: ROBOTIS OpenManipulator-X, Leader Arm (OMX-L), DYNAMIXEL XL330-M288-T, XL330-M077-T, STP 3D CAD, omx-setup, omx-doctor, U2D2, ROS 2 Lyrical, AUTOSAR, Physical AI EP84</p>
</blockquote>
<p>피지컬 AI(Physical AI) 및 로봇 모방학습 마스터 과정의 <strong>2일차(Day 2)</strong> 교육 정리입니다.<br />어제(Day 1) 완성한 ROS 2 DDS 미들웨어와 리눅스 1ms 통신 커널 환경 위에서, 오늘은 본격적으로 작업자가 손으로 쥐고 시범을 보이는 마스터 기기인 <strong>리더 암(Leader Arm, OMX-L)</strong>의 하드웨어 조립과 모터 구성, 그리고 현업 로보틱스 질의응답 및 피지컬 AI 세미나 인사이트를 다루었습니다.</p>
<hr />
<h2 id="1-리더-암leader-arm-omx-l의-역할과-기구학적-특성">1. 리더 암(Leader Arm, OMX-L)의 역할과 기구학적 특성</h2>
<p>모방학습(Imitation Learning) 시스템에서 리더 암은 사람이 로봇에게 작업을 가르쳐주는 <strong>'물리적 입력 장치(Master Controller)'</strong> 역할을 수행합니다.</p>
<pre><code class="language-text">[사람의 손 동작 입력]
        ↓
[리더 암(OMX-L): 6개 XL330 모터가 무토크(Torque-off) 상태에서 관절 각도 정밀 센싱]
        ↓ (100Hz 초고속 각도 스트리밍)
[ROS 2 / LeRobot 텔레오퍼레이션 노드]
        ↓ (추종 제어 및 토크 인가)
[팔로워 암(OMX-F): 작업 환경에서 물체를 파지하고 조작]</code></pre>
<ul>
<li><strong>무토크 센싱(Zero-Torque Sensing)</strong>: 리더 암은 스스로 힘을 내어 움직이는 것이 아니라, 사람이 움직이는 대로 저항 없이 따라오면서 각 관절의 회전각(tick / radian)을 엔코더로 읽어내야 합니다.</li>
<li><strong>역구동성(Back-drivability)의 중요성</strong>: 모터 내부 기어 마찰이 너무 크면 조작자가 피로감을 느끼고 미세한 조작이 불가능해집니다. 리더 암 전체가 경량 프레임과 저마찰 다이나믹셀로 설계된 이유입니다.</li>
</ul>
<hr />
<h2 id="2-리더-암-3d-cad-모델-분석-printables--stp">2. 리더 암 3D CAD 모델 분석 (Printables &amp; STP)</h2>
<p>리더 암은 공식 3D 모델 파일(<code>omx-aileader.stp</code>, <a href="https://www.printables.com/model/1696210-omx-leader/files">Printables 오픈소스 모델</a>)로 제공되어 3D 프린팅 또는 기구 설계 수정이 가능합니다.</p>
<pre><code class="language-text">[리더 암 관절 배치도]
         [Joint 6: 트리거 손잡이] (XL330-M077-T, ID 6)
                  │
         [Joint 5: 손목 피치/롤] (XL330-M288-T, ID 5)
                  │
         [Joint 4: 손목 요]     (XL330-M288-T, ID 4)
                  │
         [Joint 3: 엘보우(팔꿈치)] (XL330-M288-T, ID 3)
                  │
         [Joint 2: 숄더(어깨)]   (XL330-M288-T, ID 2)
                  │
         [Joint 1: 베이스 회전]  (XL330-M288-T, ID 1)
         [고정 베이스 마운트]</code></pre>
<ul>
<li><strong>프레임 구조</strong>: 엔지니어링 플라스틱 기반의 경량 링크 브라켓 구조로 설계되어 조작 시 손목에 가해지는 관성 하중(Inertia)을 극소화했습니다.</li>
<li><strong>3D STP 파일 활용</strong>: 로봇팔의 링크 길이($L_1, L_2, L_3$)와 질량 중심(CoM), 관성 텐서(Inertia Matrix)를 정확히 추출하여 URDF 및 가제보(Gazebo) 시뮬레이션 모델에 그대로 반영할 수 있습니다.</li>
</ul>
<hr />
<h2 id="3-다이나믹셀-모터-구성-및-스펙-비교-왜-m077을-섞어-쓸까">3. 다이나믹셀 모터 구성 및 스펙 비교: 왜 M077을 섞어 쓸까?</h2>
<p>리더 암에는 6개의 스마트 액추에이터가 전부 <strong>5V 소형 다이나믹셀(XL330 시리즈)</strong>로 구성되어 있습니다. 하지만 관절 번호에 따라 모터 세부 품번이 다릅니다.</p>
<table>
<thead>
<tr>
<th align="center">관절</th>
<th align="center">모터 모델명</th>
<th align="center">모터 ID</th>
<th align="center">감속비</th>
<th align="center">정격 토크</th>
<th align="center">무부하 속도</th>
<th align="left">선정 이유 및 특성</th>
</tr>
</thead>
<tbody><tr>
<td align="center"><strong>Joint 1</strong></td>
<td align="center"><strong>XL330-M288-T</strong></td>
<td align="center"><code>1</code></td>
<td align="center">288:1</td>
<td align="center">0.52 N·m (at 5V)</td>
<td align="center">61 rpm</td>
<td align="left">베이스 회전 축, 안정적인 각도 지지력</td>
</tr>
<tr>
<td align="center"><strong>Joint 2</strong></td>
<td align="center"><strong>XL330-M288-T</strong></td>
<td align="center"><code>2</code></td>
<td align="center">288:1</td>
<td align="center">0.52 N·m</td>
<td align="center">61 rpm</td>
<td align="left">숄더(어깨) 축, 팔 전체의 자중 분산</td>
</tr>
<tr>
<td align="center"><strong>Joint 3</strong></td>
<td align="center"><strong>XL330-M288-T</strong></td>
<td align="center"><code>3</code></td>
<td align="center">288:1</td>
<td align="center">0.52 N·m</td>
<td align="center">61 rpm</td>
<td align="left">엘보우(팔꿈치) 축, 정밀한 링크 제어</td>
</tr>
<tr>
<td align="center"><strong>Joint 4</strong></td>
<td align="center"><strong>XL330-M288-T</strong></td>
<td align="center"><code>4</code></td>
<td align="center">288:1</td>
<td align="center">0.52 N·m</td>
<td align="center">61 rpm</td>
<td align="left">손목 회전(Wrist Roll) 축</td>
</tr>
<tr>
<td align="center"><strong>Joint 5</strong></td>
<td align="center"><strong>XL330-M288-T</strong></td>
<td align="center"><code>5</code></td>
<td align="center">288:1</td>
<td align="center">0.52 N·m</td>
<td align="center">61 rpm</td>
<td align="left">손목 꺾임(Wrist Pitch) 축</td>
</tr>
<tr>
<td align="center"><strong>Joint 6</strong></td>
<td align="center"><strong>XL330-M077-T</strong></td>
<td align="center"><code>6</code></td>
<td align="center"><strong>77:1</strong></td>
<td align="center"><strong>0.22 N·m</strong></td>
<td align="center"><strong>226 rpm</strong></td>
<td align="left"><strong>핸들 트리거(그리퍼 조작용 저마찰 모터)</strong></td>
</tr>
</tbody></table>
<h3 id="🔍-핵심-포인트-6번-관절에-xl330-m077-t를-채택한-이유">🔍 핵심 포인트: 6번 관절에 XL330-M077-T를 채택한 이유</h3>
<ul>
<li>조작자는 6번 모터에 연결된 방아쇠 형태의 핸들을 검지 손가락으로 당기거나 놓으면서 팔로워 그리퍼의 열림/닫힘을 조종합니다.</li>
<li>만약 여기에 288:1 고감속 모터(<code>M288</code>)를 사용하면 내부 기어 마찰 때문에 손가락이 뻑뻑하고 피로도가 급증하며, 미세한 파지력 제어가 불가능해집니다.</li>
<li>기어비가 낮은 <strong>77:1 저감속 모터(<code>M077</code>)</strong>를 적용함으로써 기어 마찰저항을 획기적으로 낮추어 사람의 손가락 움직임에 부드럽고 민첩하게 반응하도록 설계되었습니다.</li>
</ul>
<hr />
<h2 id="4-리더-암-조립-실전-노하우--혼-정렬alignment-원칙">4. 리더 암 조립 실전 노하우 &amp; 혼 정렬(Alignment) 원칙</h2>
<blockquote>
<p>📖 <strong>공식 조립 가이드 영상</strong>: <a href="https://docs.robotis.com/docs/systems/omx/quick_start_guide/assembly_guide/?model=leader&amp;view=videos">ROBOTIS Assembly Guide - Leader</a></p>
</blockquote>
<h3 id="①-모터-혼horn-180도-정렬-가장-중요한-실수-방지-팁">① 모터 혼(Horn) 180도 정렬 (가장 중요한 실수 방지 팁)</h3>
<ul>
<li>다이나믹셀 모터의 출력축 혼에는 작은 1자형 눈금 표식이 있습니다.</li>
<li>조립 전 DYNAMIXEL Wizard 2.0 또는 수동 정렬을 통해 엔코더 중앙값인 <strong><code>2048 tick (180°)</code></strong> 위치에 맞추고, 눈금 선이 브라켓의 기준선과 정확히 일치하도록 조립해야 합니다.</li>
<li><strong>주의</strong>: 혼이 1~2개 기어 이빨(Tooth)만큼 틀어진 상태로 조립되면 하드웨어 조립 후 ROS 2 기구학 원점 및 텔레옵 매핑 시 심각한 각도 오프셋이 발생합니다.</li>
</ul>
<h3 id="②-데이지-체인daisy-chain-배선과-전원-주의">② 데이지 체인(Daisy Chain) 배선과 전원 주의</h3>
<ul>
<li>리더 암의 6개 모터는 3핀 케이블로 직렬 데이지 체인 연결됩니다.</li>
<li>모터 회전 반경 내에서 케이블이 당겨져 뽑히거나 모터 기어 사이에 씹히지 않도록 관절마다 적절한 여유(Slack) 루프를 주어야 합니다.</li>
<li>리더 암은 <strong>5V 전용</strong>입니다. 내일 다룰 팔로워 암의 12V 전원 케이블과 혼동하여 직결하면 모터 내부 회로가 소손되므로 주의해야 합니다.</li>
</ul>
<hr />
<h2 id="5-robotis-omx-조립-트러블슈팅-및-진단-툴">5. ROBOTIS OMX 조립 트러블슈팅 및 진단 툴</h2>
<p>조립을 마친 후 모터 인식 실패나 통신 에러가 발생할 때 활용하는 두 가지 표준 해결 방법입니다.</p>
<h3 id="옵션-1-단계별-명령어-복사·붙여넣기-방식-국문-가이드">[옵션 1] 단계별 명령어 복사·붙여넣기 방식 (국문 가이드)</h3>
<p>👉 <a href="https://huggingface.co/lerobot-omx/omx-setup">Hugging Face lerobot-omx / omx-setup</a></p>
<ul>
<li>리눅스 권한 설정(<code>dialout</code>), OpenRB-150 보드 펌웨어 업로드, 모터 ID 일괄 할당 및 초기 위치 캘리브레이션 전 과정을 한 줄씩 복사해 실행할 수 있는 초심자 친화적 가이드입니다.</li>
</ul>
<h3 id="옵션-2-cli-자동-진단-툴-omx-doctor-활용-영문-공식-툴">[옵션 2] CLI 자동 진단 툴 <code>omx-doctor</code> 활용 (영문 공식 툴)</h3>
<p>👉 <a href="https://github.com/yanwoo8/omx-doctor">GitHub - yanwoo8/omx-doctor</a></p>
<ul>
<li>터미널에서 로봇 연결 상태를 원클릭으로 정밀 진단하는 오픈소스 유틸리티입니다.</li>
</ul>
<pre><code class="language-bash"># omx-doctor 설치 및 진단 실행 예시
pip install omx-doctor
omx-doctor check --port /dev/ttyACM0</code></pre>
<ul>
<li><strong>진단 항목</strong>: 6개 모터 통신 핑(Ping) 응답 여부, ID 중복 감지, 현재 인가 전압(V), 펌웨어 버전 불일치, Baudrate(1Mbps) 세팅 상태를 컬러풀한 리포트로 출력해 결함 부위를 즉시 찾아냅니다.</li>
</ul>
<hr />
<h2 id="6-표윤석-박사님-교재-ros-로봇-센서-및-다이나믹셀-모터-제어-체계">6. [표윤석 박사님 교재] ROS 로봇 센서 및 다이나믹셀 모터 제어 체계</h2>
<p>수업 중 다룬 표윤석 박사님의 ROS 표준 교재(P.204~243) 핵심 내용 요약입니다.</p>
<h3 id="①-ros-센서-패키지-생태계">① ROS 센서 패키지 생태계</h3>
<ul>
<li><strong>카메라 (USB / Stereo / Depth)</strong>: <code>uvc_camera</code>, <code>openni2_camera</code>, <code>realsense-camera</code>, <code>oCam-Stereo</code>. RViz에서 Fixed Frame을 설정하고 <code>/image_raw</code> 및 <code>PointCloud2</code> 토픽으로 3D 공간 데이터를 시각화합니다.</li>
<li><strong>LiDAR (LDS / RPLiDAR / HOKUYO)</strong>: 2D 라이다 데이터를 <code>/scan</code> 토픽으로 수신하여 2차원 평면 지도 작성(SLAM)에 활용합니다.</li>
<li><strong>IMU 센서</strong>: <code>myahrs_driver</code> 등을 통해 로봇의 가속도 및 3차원 자세 각(Roll, Pitch, Yaw)을 융합합니다.</li>
</ul>
<h3 id="②-다이나믹셀-제어-패키지-dynamixelsdk--workbench">② 다이나믹셀 제어 패키지: DynamixelSDK &amp; Workbench</h3>
<ul>
<li><strong>DynamixelSDK</strong>: C++, Python, Java 등 멀티 플랫폼을 지원하며 DYNAMIXEL Protocol 2.0 패킷을 직접 생성·송수신하는 로우레벨 코어 라이브러리입니다.</li>
<li><strong>dynamixel_workbench</strong>: ROS 환경에서 다이나믹셀을 한층 쉽게 제어할 수 있도록 GUI 튜닝 툴과 표준 조인트 컨트롤러 노드를 제공합니다.</li>
</ul>
<hr />
<h2 id="7-현업-로보틱스-질의응답--엔지니어링-인사이트">7. 현업 로보틱스 질의응답 &amp; 엔지니어링 인사이트</h2>
<p>과거 ROS 과정에서 철도기술연구원, LG전자, 엔티렉스, 국민대, 한컴MDS 등 산학연 현업 엔지니어들이 실제로 질문했던 내용들을 현대 피지컬 AI 관점에서 재해석한 핵심 문답입니다.</p>
<h3 id="q1-agvamr-및-매니퓰레이터의-모터-드라이버-구현-시-상용-수준의-완성도는-어떻게-가져가야-하는가">Q1. AGV/AMR 및 매니퓰레이터의 모터 드라이버 구현 시 상용 수준의 완성도는 어떻게 가져가야 하는가?</h3>
<ul>
<li>ROS의 공식 모터 컨트롤러 드라이버 목록(<a href="http://wiki.ros.org/Motor%20Controller%20Drivers">wiki.ros.org/Motor Controller Drivers</a>)을 분석하고, DYNAMIXEL Workbench처럼 <strong>EEPROM(불휘발성 설정: ID, Baudrate, 각도 리밋)과 RAM(실시간 제어: Goal Position, Present Current, Profile Velocity)</strong>이 철저히 분리된 상태 기계(State Machine) 구조를 벤치마킹해야 합니다.</li>
</ul>
<h3 id="q2-tcpip-통신-기반의-실시간성time-critical-한계는-어떻게-해결하는가">Q2. TCP/IP 통신 기반의 실시간성(Time-Critical) 한계는 어떻게 해결하는가?</h3>
<ul>
<li>ROS 1 시절의 취약점이었던 TCP 소켓 지연과 단일 마스터(SPOF) 문제는 <strong>ROS 2의 DDS(Data Distribution Service) 미들웨어</strong>로 완전히 전환되면서 해결되었습니다.</li>
<li>고주파수(50~100Hz) 제어 루프에는 UDP 기반의 <strong><code>BEST_EFFORT</code> QoS</strong>를 적용하고, 어제 실습한 <strong>리눅스 FTDI 커널 레이턴시 타이머 1ms 강제 고정(<code>udev rules</code>)</strong>을 병행해야 지연 없는 폐루프 제어가 가능합니다.</li>
</ul>
<h3 id="q3-matlabsimulink-연동-및-오토사autosar-플랫폼과의-관계는">Q3. MATLAB/Simulink 연동 및 오토사(AUTOSAR) 플랫폼과의 관계는?</h3>
<ul>
<li>자동차 및 고신뢰성 제어 분야의 표준인 <strong>오토사(AUTOSAR)</strong>와 산업용 Rapid Prototyping 툴(MDS 오토박스 등)은 검증된 제어 판단 알고리즘을 C 코드로 자동 생성(Auto-generation)하는 데 강점이 있습니다.</li>
<li>최근 추세는 고신뢰성 코어 제어기는 AUTOSAR 표준을 따르되, 외부 AI 센서 데이터 융합 및 고차원 모방학습·VLA 추론 파이프라인은 <strong>ROS 2(Humble/Jazzy 및 향후 차기 배포판인 Lyrical 계열)</strong>로 연결하는 하이브리드 아키텍처가 글로벌 표준으로 자리잡고 있습니다.<ul>
<li>참고: <a href="https://wiki.ros.org/Distributions">ROS 배포판 역사</a> 및 <a href="https://docs.ros.org/en/lyrical/">ROS 2 Lyrical 문서</a></li>
</ul>
</li>
</ul>
<hr />
<h2 id="8-세미나-리뷰-physical-ai의-현재와-미래-sudoremove-박종현-대표-ep-84">8. [세미나 리뷰] Physical AI의 현재와 미래 (sudoremove 박종현 대표, EP 84)</h2>
<blockquote>
<p>📺 <strong>시청 영상</strong>: <a href="https://www.youtube.com/watch?v=MZdhBBvUmvU&amp;t=2517s">EP 84. Physical AI를 알아보자 (sudoremove 박종현 대표)</a></p>
</blockquote>
<p>조립 실습과 병행하여 시청한 피지컬 AI 심층 대담 영상의 주요 논점 정리입니다.</p>
<ol>
<li><strong>LLM에서 Physical AI / VLA로의 전환</strong>:<ul>
<li>텍스트를 생성하는 챗봇 단계를 지나, 이제는 인공지능이 물리적 실체(Embodied Entity)를 갖고 실제 세계의 물체를 다루는 피지컬 AI가 차세대 최대 격전지입니다.</li>
<li>Boston Dynamics의 신형 전동식 Atlas부터 Figure 02(Helix), 그리고 시각·언어·촉각이 결합된 <strong>VTLA(Vision-Tactile-Language-Action)</strong> 사례까지 물리 세계와의 상호작용이 현실화되고 있습니다.</li>
</ul>
</li>
<li><strong>로봇 행동(Action) 데이터의 병목과 텔레오퍼레이션</strong>:<ul>
<li>텍스트나 이미지는 웹 크롤링을 통해 수억 건을 손쉽게 긁어모을 수 있지만, 로봇의 물리 액션(모터 토크, 관절 궤적, 접촉력) 데이터는 인터넷에 존재하지 않습니다.</li>
<li>따라서 <strong>사람이 리더 암을 직접 쥐고 작업 시범을 보여주는 텔레오퍼레이션(Teleoperation)</strong>과 시뮬레이션 합성 데이터, 그리고 시간축 증강 기법이 모방학습 파운데이션 모델을 만드는 유일무이한 열쇠입니다.</li>
</ul>
</li>
<li><strong>토큰의 수렴 진화 (영상 41분 57초 부근, <code>t=2517s</code>)</strong>:<ul>
<li>인간의 자연 지능이 원초적인 신체 운동(Motion)에서 시작하여 언어(Language)라는 고차원 추상명사로 발달했듯이, 로봇 AI 역시 시각 토큰, 언어 토큰, 그리고 물리 액션 토큰이 하나의 멀티모달 공간으로 수렴 진화하고 있습니다.</li>
<li>오늘 우리가 조립한 작은 리더 암이 바로 이러한 거대한 피지컬 AI 생태계에 양질의 물리 액션 토큰을 주입하는 가장 첫 단추인 셈입니다.</li>
</ul>
</li>
</ol>
<hr />
<h2 id="9-day-3-내일-실습-예고">9. Day 3 (내일) 실습 예고</h2>
<p>내일(<strong>11.04 수요일, Day 3</strong>)은 리더 암에 이어 실제 작업 환경에서 물체를 집어 올리는 <strong>팔로워 암(Follower Arm, OMX-F) 조립 및 그리퍼 메커니즘 구성</strong>으로 들어갑니다.</p>
<ul>
<li>고토크 <strong>XL430 (12V)</strong> 모터와 <strong>XL330 (5V)</strong> 모터의 하이브리드 결합 방식</li>
<li>DC-DC 강압 컨버터(12V → 5V) 배선 및 전압 혼촉 방지 요령</li>
<li>평행 병진 그리퍼 조립 및 미끄럼 방지 패드 세팅</li>
</ul>
<p>내일도 꼼꼼한 조립 가이드와 함께 찾아오겠습니다!</p>
