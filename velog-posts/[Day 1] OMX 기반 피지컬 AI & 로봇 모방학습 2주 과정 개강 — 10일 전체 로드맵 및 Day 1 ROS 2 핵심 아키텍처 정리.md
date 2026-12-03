# [Day 1] OMX 기반 피지컬 AI & 로봇 모방학습 2주 과정 개강 — 10일 전체 로드맵 및 Day 1 ROS 2 핵심 아키텍처 정리

- Link: https://velog.io/@jungchoi1/Day-1-OMX-%EA%B8%B0%EB%B0%98-%ED%94%BC%EC%A7%80%EC%BB%AC-AI-%EB%A1%9C%EB%B4%87-%EB%AA%A8%EB%B0%A9%ED%95%99%EC%8A%B5-2%EC%A3%BC-%EA%B3%BC%EC%A0%95-%EA%B0%9C%EA%B0%95-%EB%82%A0%EC%A7%9C%EB%B3%84-%EB%A1%9C%EB%93%9C%EB%A7%B5-%EB%B0%8F-%EA%B0%95%EC%9D%98-%EC%9E%90%EB%A3%8C-%EA%B5%AC%EC%A1%B0-%EC%A0%95%EB%A6%AC
- Published: Mon, 02 Nov 2026 01:31:28 GMT

<blockquote>
<p><strong>교육 기간</strong>: 2026.11.02(월) ~ 11.06(금) / 2026.11.09(월) ~ 11.13(금) (총 2주, 10일, 80시간)<br /><strong>핵심 키워드</strong>: Physical AI, ROBOTIS OpenManipulator-X (Leader-Follower), ROS 2 Humble/Jazzy, DDS QoS, FTDI 1ms 최적화, LeRobot, Teleoperation, Behavior Cloning, ACT (Action Chunking with Transformers), Diffusion Policy</p>
</blockquote>
<p>2주간(총 10일, 80시간) 집중적으로 진행되는 <strong>ROBOTIS OpenManipulator-X(OMX) 로봇암 기반 피지컬 AI(Physical AI) 및 모방학습(Imitation Learning) 마스터 과정</strong>의 첫날입니다.<br />이번 시리즈(<strong><code>피지컬ai강의[26.11.2~11.13]</code></strong>)에서는 2주간의 교육 내용을 하루에 하나씩 상세한 기술 노트 형태로 정리하여 기록합니다.</p>
<p>첫 번째 포스트에서는 <strong>암호화 교재를 포함한 전체 교육 자료 분석</strong>을 바탕으로 확정된 <strong>10일 엔드투엔드(End-to-End) 마스터 로드맵</strong>, <strong>Day 1에 집중 실습한 ROS 2 핵심 미들웨어 아키텍처(DDS QoS, 커널 1ms 레이턴시 최적화, <code>JointState</code> 인터페이스, <code>rclpy</code> 50Hz 제어기, Launch 오케스트레이션)</strong>, 그리고 오늘 함께 시청한 <strong>피지컬 AI &amp; VLA 핵심 논문 14편 트렌드 세미나 영상 리뷰</strong>를 종합 정리합니다.</p>
<hr />
<h2 id="1-피지컬-aiphysical-ai-엔드투엔드-파이프라인">1. 피지컬 AI(Physical AI) 엔드투엔드 파이프라인</h2>
<p>이번 교육의 궁극적 목표는 사람이 리더 로봇팔을 움직여 시범(Demonstration)을 보이고, 수집된 고주파수 물리 액션 및 카메라 비전 데이터를 신경망에 학습시켜 AI가 사람의 개입 없이 스스로 환경을 인식하고 물체를 조작(Autonomous Manipulation)하게 만드는 것입니다.</p>
<pre><code class="language-text">[1단계: Teleoperate &amp; Compliance (원격 조종 &amp; 컴플라이언스)]
사람이 리더 암(OMX-L)을 조작하여 팔로워 암(OMX-F)을 100Hz로 실시간 제어하며 부드러운 순응 파지 구현
       ↓
[2단계: Microsecond Synchronized Recording (초정밀 동기화 수집)]
Wrist/Front 고해상도 카메라 영상(Observation) + 관절 위치/속도/전류(State) + 조종 입력(Action)을 HDF5/LeRobot 규격으로 저장
       ↓
[3단계: Data Engineering &amp; Action Chunking (데이터 전처리 &amp; 액션 청킹)]
[-1, +1] 정규화, 로보틱스 비전 데이터 증강(Augmentation), k=30 미래 시계열 윈도잉 및 이상치 필터링
       ↓
[4단계: Train Policy Network (정책 신경망 훈련)]
CVAE 기반 트랜스포머 아키텍처인 ACT(Action Chunking with Transformers) 및 Diffusion Policy 신경망 집중 학습
       ↓
[5단계: Temporal Ensembling &amp; Offline Evaluation (시간축 앙상블 및 정량 평가)]
RMSE, DTW(Dynamic Time Warping), Jerk(가속도 변화율) 및 Latent Space 분석, 지수 가중치 앙상블로 진동 억제
       ↓
[6단계: Real-time Closed-loop Rollout &amp; Flywheel (온로봇 실시간 배포 &amp; 데이터 플라이휠)]
FP16 실시간 33.3ms 추론 엔진을 실물 OMX 팔로워에 탑재, 환경 변화 보정 및 실패 케이스 미세조정(DAgger)으로 태스크 완성</code></pre>
<hr />
<h2 id="2-확정된-10일80시간-집중-교육-로드맵">2. 확정된 10일(80시간) 집중 교육 로드맵</h2>
<p>공식 마스터 교재 교안 및 실습 커리큘럼에 따른 날짜별(일차별) 8시간 집중 실습 계획입니다.</p>
<h3 id="📅-1주차-20261102--1106--하드웨어-구축-ros-2-제어-및-데이터-수집">📅 1주차 (2026.11.02 ~ 11.06) : 하드웨어 구축, ROS 2 제어 및 데이터 수집</h3>
<table>
<thead>
<tr>
<th align="left">일자 (차시)</th>
<th align="left">핵심 모듈명</th>
<th align="left">주요 실습 및 산출물</th>
<th align="center">시간</th>
</tr>
</thead>
<tbody><tr>
<td align="left"><strong>11.02 (Day 1)</strong></td>
<td align="left"><strong>ROS 2 핵심 구조 이해</strong></td>
<td align="left">• ROS 1 vs ROS 2 완전 분산형 DDS 아키텍처 비교<br />• 리눅스 USB FTDI 레이턴시 타이머 1ms udev rules 커널 최적화<br />• QoS 호환성 및 <code>ROS_DOMAIN_ID</code> 네트워크 격리 실습<br />• <code>sensor_msgs/JointState</code> 기반 50Hz 가상 조인트 퍼블리셔 노드 및 Launch 구현</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.03 (Day 2)</strong></td>
<td align="left"><strong>ROS 2 노드 통신 &amp; 매니퓰레이터 제어</strong></td>
<td align="left">• DYNAMIXEL 프로토콜 2.0 패킷 아키텍처 및 EEPROM/RAM 컨트롤 테이블 분석<br />• U2D2 하드웨어 연동, Wizard 2.0 모터 5축 진단 &amp; 1Mbps 캘리브레이션<br />• <code>open_manipulator_x_controller</code> 및 FK/IK 기구학 기초 작업공간($x,y,z$) 제어<br />• 관절 공간 제어 기반 Pick-and-Place 챌린지</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.04 (Day 3)</strong></td>
<td align="left"><strong>OMX 텔레오퍼레이션 제어</strong></td>
<td align="left">• 마스터-슬레이브 원격 제어 원리 및 리더 암(<code>OMX-L</code>) 무토크 센싱 메커니즘<br />• 듀얼 USB 포트 udev 영구 매핑(<code>ttyACM*</code> 격리)<br />• 100Hz 초고속 1:1 관절 미러링 파이프라인 구축<br />• 모션 스무딩 저주파 통과 필터(LPF) 및 데드맨 스위치(Dead-man's switch) 안전 로직</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.05 (Day 4)</strong></td>
<td align="left"><strong>팔로워 암 조작 및 그리퍼 제어</strong></td>
<td align="left">• 팔로워 암(<code>OMX-F</code>) 전류 기반 위치 제어 모드(Current-based Position Control) 전환<br />• 병진 그리퍼 파지 역학 및 부드러운 물체 적응형 파지(Adaptive Soft Grasping)<br />• 센서리스(Sensor-less) 외력 감지 및 가상 컴플라이언스(Virtual Compliance)<br />• 와치독 모니터 및 관절 각도 클램핑 내장 지능형 통합 제어기</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.06 (Day 5)</strong></td>
<td align="left"><strong>모방학습 데이터셋 수집</strong></td>
<td align="left">• Wrist/Front USB 웹캠 및 OAK 뎁스 카메라 파이프라인 연동<br />• 마이크로초($\mu s$) 단위 이종 센서(비전-관절각-액션) 시간 동기화(Time Synchronization)<br />• HDF5 및 Hugging Face LeRobot 표준 포맷 기반 고성능 비동기 레코더 개발<br />• 종이컵 파지 태스크 30개 데몬스트레이션 에피소드 실전 수집 랩</td>
<td align="center">8H</td>
</tr>
</tbody></table>
<hr />
<h3 id="📅-2주차-20261109--1113--데이터-엔지니어링-정책-신경망-훈련--실기-롤아웃">📅 2주차 (2026.11.09 ~ 11.13) : 데이터 엔지니어링, 정책 신경망 훈련 &amp; 실기 롤아웃</h3>
<table>
<thead>
<tr>
<th align="left">일자 (차시)</th>
<th align="left">핵심 모듈명</th>
<th align="left">주요 실습 및 산출물</th>
<th align="center">시간</th>
</tr>
</thead>
<tbody><tr>
<td align="left"><strong>11.09 (Day 6)</strong></td>
<td align="left"><strong>데몬스트레이션 데이터 검증·변환</strong></td>
<td align="left">• 수집된 30개 HDF5 원시 데이터 유효성 검증 및 이상치 필터링<br />• 상태/행동 수치 Min-Max 정규화(<code>dataset_stats.json</code>) 및 비전 데이터 증강<br />• 미래 $k=30$ 스텝 시계열 윈도잉 &amp; 액션 청킹(Action Chunking) 변환<br />• 고성능 PyTorch Dataset &amp; DataLoader 구축 및 GPU 로딩 벤치마크</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.10 (Day 7)</strong></td>
<td align="left"><strong>모방학습 정책 신경망 모델 훈련</strong></td>
<td align="left">• Behavior Cloning 및 ACT(Action Chunking with Transformers) CVAE 아키텍처 해부<br />• Spatial Softmax ResNet-18 비전 인코더 및 멀티모달 토크나이저 구현<br />• L1 Loss + KL-Divergence 최적화 목적함수 설계 및 Diffusion Policy 비교<br />• 100 Epoch GPU 집중 훈련, 실시간 Loss 수렴 진단 및 Best 가중치 도출</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.11 (Day 8)</strong></td>
<td align="left"><strong>모델 학습 평가 (Evaluation)</strong></td>
<td align="left">• Temporal Ensembling(시간축 지수 평활 가중 앙상블) 노이즈 저감 알고리즘 적용<br />• 정량 궤적 평가지표(RMSE, Dynamic Time Warping, Jerk) 산출<br />• 잠재 공간(Latent Space) 시각화 및 오프라인 롤아웃(Offline Rollout) 검증<br />• 실기 배포 대상 공식 프로덕션 체크포인트(<code>act_best_model.pt</code>) 패키징</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.12 (Day 9)</strong></td>
<td align="left"><strong>모델 배포 및 실시간 추론 (Rollout)</strong></td>
<td align="left">• FP16 기반 33.3ms(30Hz) 실시간 추론 엔진 구축 및 ROS 2 노드 바인딩<br />• 환경 불일치(조명 강도, 책상 반사광, 카메라 미세 흔들림) 오차 보정<br />• 실물 OMX 팔로워 로봇 자율 구동(<code>lerobot-rollout</code>) 실기 테스트<br />• 실전 폐루프(Closed-loop) 자율 파지 종합 랩 수행</td>
<td align="center">8H</td>
</tr>
<tr>
<td align="left"><strong>11.13 (Day 10)</strong></td>
<td align="left"><strong>목표 태스크 수행 및 개선</strong></td>
<td align="left">• 복합 조작 태스크: 종이컵 픽앤스택(Delicate Cup Pick &amp; Stack) 챌린지 수행<br />• DAgger 방식 휴먼 개입 미세조정 데이터 추가 수집 및 데이터 플라이휠 가동<br />• 기본 모델(Day 9) vs 개선 모델(Day 10) 정량 비교 어블레이션 리포트 도출<br />• 서비스 로봇 SI 관제 시스템(FMS, AMR 연동) 응용 사례 고찰 및 최종 프로젝트 인증</td>
<td align="center">8H</td>
</tr>
</tbody></table>
<hr />
<h2 id="3-day-1-핵심-기술-실습-심층-정리">3. [Day 1] 핵심 기술 실습 심층 정리</h2>
<p>오늘 8시간 동안 진행된 <strong>Day 1 ROS 2 아키텍처 및 통신 환경 구축</strong>의 핵심 기술적 디테일입니다.</p>
<h3 id="①-리눅스-시리얼-지연-최적화-ftdi-1ms-latency-timer-udev-rule">① 리눅스 시리얼 지연 최적화 (FTDI 1ms Latency Timer udev Rule)</h3>
<p>로봇 매니퓰레이터를 100Hz 제어 루프로 구동할 때 리눅스 커널의 기본 USB 시리얼 드라이버(<code>ftdi_sio</code>)가 16ms 버퍼링 대기 시간을 갖기 때문에 16Hz 수준의 극심한 통신 지연이 발생합니다. 이를 1ms로 강제 고정하는 udev 룰을 적용했습니다.</p>
<pre><code class="language-bash"># /etc/udev/rules.d/99-robotis-devices.rules 생성
sudo tee /etc/udev/rules.d/99-robotis-devices.rules &lt;&lt; 'EOF'
ACTION==&quot;add&quot;, SUBSYSTEM==&quot;usb-serial&quot;, DRIVER==&quot;ftdi_sio&quot;, ATTR{latency_timer}=&quot;1&quot;
KERNEL==&quot;ttyUSB*&quot;, ATTRS{idVendor}==&quot;0403&quot;, ATTRS{idProduct}==&quot;6014&quot;, MODE:=&quot;0666&quot;, GROUP:=&quot;dialout&quot;
KERNEL==&quot;ttyUSB*&quot;, ATTRS{idVendor}==&quot;0403&quot;, ATTRS{idProduct}==&quot;6001&quot;, MODE:=&quot;0666&quot;, GROUP:=&quot;dialout&quot;
EOF

# 룰 리로드 및 적용
sudo udevadm control --reload-rules
sudo udevadm trigger</code></pre>
<h3 id="②-dds-미들웨어-통신-격리-ros_domain_id-및-4대-qos-정책">② DDS 미들웨어 통신 격리 (<code>ROS_DOMAIN_ID</code>) 및 4대 QoS 정책</h3>
<ul>
<li><strong>멀티캐스트 혼선 방지</strong>: 실습실 내 수십 대의 PC와 로봇이 동일 네트워크에 물려 있을 때 토픽 간섭을 차단하기 위해 좌석 번호별로 <code>export ROS_DOMAIN_ID=N</code>을 영구 등록했습니다.</li>
<li><strong>4대 핵심 QoS 매트릭스</strong>:<ol>
<li><strong>History &amp; Depth</strong>: <code>KEEP_LAST</code> (Depth=10 설정) vs <code>KEEP_ALL</code></li>
<li><strong>Reliability</strong>: 중요한 제어 명령용 <code>RELIABLE</code>(TCP형 재전송) vs 고주파수 센서/영상용 <code>BEST_EFFORT</code>(UDP형 초저지연)</li>
<li><strong>Durability</strong>: 일반 메시지용 <code>VOLATILE</code> vs 늦게 들어온 노드에게도 최신 모델/좌표계를 전달하는 <code>TRANSIENT_LOCAL</code></li>
<li><strong>호환성 법칙</strong>: Subscriber의 요구 수준이 Publisher 제공 수준보다 엄격하면($Rx \le Tx$) 통신이 성립하지 않으므로, 고속 조인트 스트리밍 수신 시 Subscriber의 QoS도 반드시 <code>BEST_EFFORT</code>로 매칭해야 합니다.</li>
</ol>
</li>
</ul>
<h3 id="③-로봇-표준-관절-인터페이스-sensor_msgsmsgjointstate">③ 로봇 표준 관절 인터페이스 (<code>sensor_msgs/msg/JointState</code>)</h3>
<p>모방학습 HDF5 시계열 데이터셋의 척추가 되는 표준 조인트 메시지 구조를 분석했습니다.</p>
<pre><code class="language-text">std_msgs/Header header
  builtin_interfaces/Time stamp  # 나노초 정밀 타임스탬프 (이종 센서 동기화 핵심)
  string frame_id                # 기준 좌표계 ('base_link')
string[] name                    # ['joint1', 'joint2', 'joint3', 'joint4', 'gripper']
float64[] position               # 관절 위치 [rad] / 그리퍼 간격 [m]
float64[] velocity               # 관절 각속도 [rad/s]
float64[] effort                 # 관절 토크 / 전류 [Nm 또는 mA]</code></pre>
<h3 id="④-rclpy-기반-50hz-가상-조인트-퍼블리셔-노드-개발">④ <code>rclpy</code> 기반 50Hz 가상 조인트 퍼블리셔 노드 개발</h3>
<p><code>ament_python</code> 빌드 타입으로 <code>omx_core_tutorial</code> 패키지를 생성하고, 사인파(Sine wave) 기반의 부드러운 궤적을 50Hz 주기로 퍼블리싱하는 파이썬 노드와 Launch 파일을 구성하여 RViz2 3D 뷰어와 연동했습니다.</p>
<pre><code class="language-python"># virtual_joint_publisher.py 핵심 타이머 루프
def timer_callback(self):
    msg = JointState()
    msg.header.stamp = self.get_clock().now().to_msg()
    msg.header.frame_id = 'base_link'
    msg.name = ['joint1', 'joint2', 'joint3', 'joint4', 'gripper']

    t = self.step_ * self.timer_period_
    msg.position = [
        0.5 * math.sin(t),        # Joint 1
        0.3 * math.cos(t),        # Joint 2
        -0.4 * math.sin(t),       # Joint 3
        0.2 * math.cos(t),        # Joint 4
        0.01 + 0.01 * math.sin(2*t) # Gripper
    ]
    self.joint_pub_.publish(msg)
    self.step_ += 1</code></pre>
<hr />
<h2 id="4-시청-영상-정리-피지컬-ai--vlavision-language-action-모델의-진화와-14대-핵심-논문-분석">4. [시청 영상 정리] 피지컬 AI &amp; VLA(Vision-Language-Action) 모델의 진화와 14대 핵심 논문 분석</h2>
<blockquote>
<p>📺 <strong>시청 영상</strong>: <a href="https://www.youtube.com/watch?v=8V2a8Ty5-yk">Review of 14 Key Physical AI Papers | 피지컬 AI 논문 리뷰 및 기술 흐름 총정리</a></p>
</blockquote>
<p>오늘 실습과 더불어 함께 시청한 피지컬 AI 핵심 기술 세미나 영상의 요약입니다.<br />과거 전통적인 규칙 기반/단순 모방학습에서 오늘날 <strong>로봇 파운데이션 모델(Robot Foundation Model)</strong> 및 <strong>VLA(Vision-Language-Action)</strong>로 진화해 온 14편의 핵심 논문 흐름을 4개 축으로 나누어 분석했습니다.</p>
<h3 id="🌐-1-데이터-스케일링과-범용-로봇-정책-generalist-policies">🌐 1. 데이터 스케일링과 범용 로봇 정책 (Generalist Policies)</h3>
<ul>
<li><strong>Octo (2024, arXiv:2405.12213)</strong>: 서로 다른 기구학(Kinematics)과 다양한 카메라 환경을 가진 수많은 로봇 데이터를 하나로 통합하여 학습할 수 있도록 설계된 오픈소스 범용 로봇 정책 모델입니다.</li>
<li><strong>OpenVLA (2024, arXiv:2406.09246)</strong>: 사전 학습된 비전-언어 모델(Llama-2, Prismatic VLM)을 백본으로 삼아, 인터넷 수준의 상식과 공간적 이해를 로봇의 물리적 제어 액션 토큰으로 직접 변환하는 7B 파라미터의 대표적인 오픈소스 VLA입니다.</li>
</ul>
<h3 id="⚙️-2-아키텍처-혁신-연속-행동-생성-및-정밀-조작-architecture-breakthroughs">⚙️ 2. 아키텍처 혁신: 연속 행동 생성 및 정밀 조작 (Architecture Breakthroughs)</h3>
<ul>
<li><strong>Diffusion Policy (2023)</strong>: 복잡한 다중 모드(Multimodal) 행동 분포를 기존 회귀 모델 대신 확산 확률 모델(DDPM)로 모델링하여 높은 정밀도를 달성한 기념비적 연구입니다.</li>
<li><strong>ACT (Action Chunking with Transformers, 2023)</strong>: 이번 2주 과정의 핵심 실습 모델로, CVAE(조건부 변분 오토인코더) 잠재 공간과 트랜스포머를 결합하여 미래 $k$스텝의 액션을 덩어리(Chunking)로 예측함으로써 시계열 오차 누적을 획기적으로 해결했습니다.</li>
<li><strong>$\pi_0$ (Pi0, Physical Intelligence, 2024, arXiv:2410.24164)</strong>: Flow Matching 기법을 결합하여 기존 디퓨전보다 훨씬 빠르고 정교하게 연속 궤적을 생성하며 복잡한 양팔 조작(빨래 개기, 물건 상자 담기 등)을 완벽히 수행하는 차세대 VLA 아키텍처입니다.</li>
<li><strong>CogACT (2024, arXiv:2411.19650)</strong>: VLM의 고차원 '인지(Cognition)' 능력과 DiT(Diffusion Transformer)의 정밀 '행동(Action)' 생성기를 시너지화하여 성능과 추론 안정성을 동시에 끌어올린 모델입니다.</li>
<li><strong>RoboVLMs (2024, arXiv:2412.14058)</strong>: 장기 작업(Long-horizon Tasks)에 맞게 VLM의 시각-언어 시퀀스 토큰 구조를 로보틱스에 최적화했습니다.</li>
</ul>
<h3 id="🧠-3-대규모-인프라--물리적-추론-embodied-reasoning">🧠 3. 대규모 인프라 &amp; 물리적 추론 (Embodied Reasoning)</h3>
<ul>
<li><strong>Gemini Robotics (Google DeepMind, 2025, arXiv:2503.20020)</strong>: 구글 제미니의 멀티모달 상식과 심층 추론(Physical World Reasoning) 능력을 로봇 제어 루프에 직결하여, &quot;깨지기 쉬운 컵을 조심히 옮겨줘&quot;와 같은 복합적 명령을 물리적 제약 속에서 자율적으로 기획·수행합니다.</li>
<li><strong>NVIDIA GR00T (2025, arXiv:2503.14734)</strong>: 옴니버스(Isaac Sim) 시뮬레이션 기반 대규모 합성 데이터와 실세계를 잇는 엔비디아의 휴머노이드 범용 파운데이션 모델 생태계입니다.</li>
</ul>
<h3 id="⚡-4-엣지edge-최적화-및-온디바이스-실시간-vla-real-time-deployment">⚡ 4. 엣지(Edge) 최적화 및 온디바이스 실시간 VLA (Real-time Deployment)</h3>
<p>로봇 관절 제어에는 보통 30Hz~100Hz의 높은 제어 주파수가 요구되므로 거대한 VLA를 실물 로봇(Jetson 등)에서 구동하기 위한 경량화 기술이 급부상했습니다.</p>
<ul>
<li><strong>BitVLA (2025, arXiv:2506.07530)</strong>: 1-bit 양자화를 통해 VLA의 메모리 대역폭과 연산량을 극한으로 압축하여 엣지 디바이스에서도 초저지연 구동을 가능하게 한 연구입니다.</li>
<li><strong>PD-VLA (2025, arXiv:2503.02310)</strong>: 병렬 디코딩(Parallel Decoding)을 통해 연속 액션 생성 지연을 대폭 단축했습니다.</li>
<li><strong>RTC (Real-Time Control, 2025, arXiv:2506.07339)</strong>: 실시간 피드백 루프에서 연산 딜레이로 인한 오차를 예측·보상하는 동적 제어 프레임워크입니다.</li>
</ul>
<hr />
<h3 id="💡-이번-2주-실습-과정과의-직접적인-연계-시사점">💡 이번 2주 실습 과정과의 직접적인 연계 시사점</h3>
<ol>
<li><strong>시작은 양질의 물리 액션 데이터(Demonstration)</strong>: 최신 VLA나 파운데이션 모델 역시 근본은 사람이 직접 시범을 보인 정밀한 텔레옵 데이터(관절 각도, 속도, 토크, 카메라 시야)에서 출발합니다. 화·수·목에 진행할 <strong>리더-팔로워 텔레오퍼레이션과 금요일의 마이크로초 동기화 HDF5 레코딩</strong>이 바로 이 핵심 기초 체력입니다.</li>
<li><strong>ACT와 LeRobot의 실전성</strong>: 2주차에 집중 훈련할 <strong>ACT(Action Chunking with Transformers)</strong>는 현재 Hugging Face LeRobot과 피지컬 AI 산업계에서 가장 안정적이고 검증된 정책 신경망으로, 복잡한 VLA로 나아가는 최고의 발판입니다.</li>
<li><strong>실시간 폐루프(Closed-loop) 제어의 중요성</strong>: Day 1에서 구축한 1ms 시리얼 레이턴시 최적화와 향후 적용할 <strong>시간축 지수 평활 앙상블(Temporal Ensembling)</strong>은 최신 VLA 논문들이 해결하고자 하는 '실시간성(Real-time)' 및 '모션 떨림 방지'의 정석 기법입니다.</li>
</ol>
<hr />
<h2 id="5-전체-강의-자료-및-서비스-로봇-si-연계-구조">5. 전체 강의 자료 및 서비스 로봇 SI 연계 구조</h2>
<p>전체 강의 리포지토리(<code>physical_ai/</code>)에는 OMX 로봇암 모방학습뿐만 아니라 현업 상용 로봇 도입을 위한 서비스 로봇 SI 교재 및 상용 로봇 관제 매뉴얼이 통합 구축되어 있습니다.</p>
<pre><code class="language-text">physical_ai/
├── 📁 001 주차-OMX 기반 모방 학습 과정 (메인 실습 트랙)
│   ├── 📂 000-수업 개요 및 Physical AI 트렌드 논문 14편 (Octo, OpenVLA, Pi0 등)
│   ├── 📂 000-실습 환경 조합 (Ubuntu 직접 설치, WSL2, Docker, VMware 6종 가이드)
│   ├── 📂 001-시간표 (80시간 공인 커리큘럼 제안본)
│   ├── 📂 002-교재 (272쪽 마스터 교재 &amp; ROS 통합교재)
│   ├── 📂 003-WSL2 설치 및 Docker 컨테이너 GPU 패스스루 환경
│   └── 📂 900~981-OMX 하드웨어 조립 매뉴얼, LeRobot 공식 튜토리얼 및 실습 영상
│
└── 📁 로봇 모방 학습 기초 &amp; 서비스 로봇 SI 응용 과정 (산업 확장 트랙)
    ├── 📂 000-ROS 기초 공통 실습 (ROS 1 / ROS 2 Humble·Jazzy 치트시트)
    ├── 📂 003-영상 처리 및 OAK-D 뎁스 카메라, ArUco 마커, Gazebo 시뮬레이션
    └── 📂 004~007-서비스 로봇 SI 응용 트랙 (309쪽 SI 통합교재 수록)
        ├── 물류 배송 로봇: LG CLOi ServeBot 도어 타입 매뉴얼 &amp; CLOi Cloud Station FMS 관제 시스템
        ├── 실내 서빙 로봇: 레인보우 로보틱스 RB-S100, 협동로봇 티칭 및 상용 판매 로봇 매뉴얼
        └── 안내/접수 로봇: AIden 로봇 사용자 매뉴얼, WoRV, 마음AI 플랫폼 연동</code></pre>
<hr />
<h2 id="6-내일-day-2-실습-예고">6. 내일 (Day 2) 실습 예고</h2>
<p>내일(<strong>11.03 화요일, Day 2</strong>)은 소프트웨어 가상 환경을 넘어 실제 하드웨어 박스를 개봉하고, 다이나믹셀 모터를 움직이는 본격적인 실습으로 들어갑니다.</p>
<ul>
<li><strong>DYNAMIXEL Protocol 2.0</strong> 패킷 구조 및 컨트롤 테이블(EEPROM/RAM) 완벽 분석</li>
<li><strong>U2D2</strong> 인터페이스 및 <strong>DYNAMIXEL Wizard 2.0</strong>을 통한 모터 5축 진단, 펌웨어 검증 및 ID/Baudrate(1Mbps) 설정</li>
<li><code>open_manipulator_x_controller</code> 노드 실행 및 <strong>FK(정기구학) / IK(역기구학)</strong> 기반 3차원 작업 공간 제어</li>
<li>실제 로봇팔로 블록을 집어 옮기는 <strong>Pick-and-Place Challenge</strong> 구현!</li>
</ul>
<p>내일도 생생한 실습 과정과 핵심 코드 분석으로 찾아뵙겠습니다.</p>
