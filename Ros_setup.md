====================
_ws
    src
        package
            node
====================

##包创建流程##
#第一步，用mkdir创建src

*** mkdir -p ~/[name]_ws/src ***

#第二步，运行 colcon build 初始化工作空间
*** colcon build ***

#第三步，在src下创建包
终端进入src文件夹下
通过ros2 pkg create创建一个叫做my_package的包，顺便创建一个名叫my_node的节点，创建包的开发方式为python
*** ros2 pkg create --build-type ament_python --node-name my_node my_package ***


##节点创建流程##
*** ros2 pkg create --build-type ament_python --node-name my_node my_package ***



##编译##
终端进入工作空间
*** colcon build ***

*** source install/setup.bash ***

*** ros2 run [pkg] [node] ***



ROS 采用pub/sub格式运行，可以实现解耦和面向接口的变成，灵活度更高
node：进行工作的地方
topic：传送信息的通道
message：信息的类型和种类
node通过topic发送或接收message


#查看所有topic,查看topic下的信息#
*** ros2 topic list ***
*** ros2 topic echo [topic] ***


#节点之间联系查看#
*** ros2 run rqt_graph rqt_graph ***

#方便的动作发布#
*** ros2 run rqt_publisher rqt_publisher ***

#查看某个话题发布订阅的数量，和话题下的数据类型#
*** ros2 topic info [topic] ***
