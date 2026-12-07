# Smart-yard compartment monitor

선박 블록 B-12 구획의 온도와 상대습도를 기록하는 ROS 2 Humble 실습이다. 센서 노드는 1초마다 (22 °C, 58 %RH), (23 °C, 63 %RH), (24 °C, 68 %RH)를 차례로 발행한다. 세 값은 동작을 확인하기 위한 모의 입력이다.

## 빌드

WSL Ubuntu 22.04.5 LTS에서 ROS 2 Humble ros-base와 colcon을 설치한 뒤 실행한다.

```bash
git clone https://github.com/ZhaoWenHao-DJT/smartyard-compartment-monitor.git
cd smartyard-compartment-monitor
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

## 실행

아래 각 명령은 저장소 폴더의 별도 터미널에서 실행한다. 새 터미널을 열 때마다 `source /opt/ros/humble/setup.bash`와 `source install/setup.bash`를 실행한다.

| 터미널 | 명령 |
| --- | --- |
| 수신 노드 | `ros2 run yard_monitor monitor` |
| 발행 노드 | `ros2 run yard_monitor sensor` |
| 최신 자료 조회 | `ros2 service call /yard/latest yard_interfaces/srv/GetLatest '{}'` |
| 연속 3회 측정 | `ros2 action send_goal /yard/sample yard_interfaces/action/SampleEnvironment '{samples: 3}' --feedback` |

`yard_interfaces`에는 Reading.msg, GetLatest.srv, SampleEnvironment.action이 있다. `yard_monitor`에는 Python 발행·수신 노드가 있다. 수신 노드는 구독과 함께 서비스·액션 서버를 실행한다. 처음 값을 받기 전에 조회하면 available은 false이다. 액션은 1~30개의 새로운 수신값을 모으며 측정마다 피드백을 보내고 마지막에 산술평균을 돌려준다. 같은 시점의 두 번째 요청은 거절되며 5초간 새 자료가 없으면 측정을 중단한다.

연속 세 값의 평균은 23 °C 및 63 %RH이다. 노드는 Ctrl+C로 종료한다.
