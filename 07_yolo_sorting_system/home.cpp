#include "home.h"
#include "ui_home.h"
#include <QDebug>

Home::Home(QString ip, QString port, QWidget *parent)
    : QMainWindow(parent)
    , ui(new Ui::Home)
    , udpSocket(new QUdpSocket(this))
    , tcpSocket(new QTcpSocket(this))
    , count(-1)
    , flag_stop(0)
    , serial(new QSerialPort(this))
{
    resize(1500, 1500);
    ui->setupUi(this);

    camera = NULL;
    cameraImageCapture = NULL;
    cameraViewFinder = new QCameraViewfinder(ui->widget);

    connect(udpSocket, &QUdpSocket::readyRead, this, &Home::slotRecvUdpData);
    connect(tcpSocket, &QTcpSocket::connected, this, [&](){
        ui->textBrowser->insertPlainText("conncet ok\r\n");
        tcpSocket->write("Qt", strlen("Qt"));
    });

    connect(tcpSocket, &QTcpSocket::readyRead, this, &Home::slotRecvTcpData);
//    connect(tcpSocket, &QTcpSocket::readyRead, this, [&](){
//        int recvSize = tcpSocket->bytesAvailable();
//        char buf[1024] = {0};
//        tcpSocket->read(buf, recvSize);
//        ui->textBrowser->insertPlainText(QString(buf) + "\r\n");
//    });

    searchCamera();
    serialIint();

    //connectTcpServer();
    tcpSocket->connectToHost(ip, port.toInt());
}

Home::~Home()
{
    delete ui;
}

void Home::serialIint()
{
    serialInfoList = QSerialPortInfo::availablePorts();
    for(int i = 0; i < serialInfoList.size(); i++)
    {
        QString portName = serialInfoList[i].portName();
        QString description = serialInfoList[i].description();
        QString manufacturer = serialInfoList[i].manufacturer();
        qDebug() << portName << description << manufacturer;

        if (portName == "COM1")
        {
            serial->setPortName(portName);
            serial->setBaudRate(QSerialPort::Baud9600);
            serial->setDataBits(QSerialPort::Data8);
            serial->setParity(QSerialPort::NoParity);
            serial->setStopBits(QSerialPort::OneStop);
            serial->setFlowControl(QSerialPort::NoFlowControl);

            if (serial->open(QSerialPort::ReadWrite) == false)
            {
                ui->textBrowser->insertPlainText("串口打开失败：");
                return ;
            }
            else
            {
                ui->textBrowser->insertPlainText("串口打开成功：");
                return ;
            }
        }
    }
}

void Home::slotRecvTcpData()
{
    if (-1 == count)
    {
        tcpSocket->read((char *)&count, sizeof(count));
        if (0 == -1)
        {
            count = -1;

            if (0 == flag_stop)
            {
                cameraImageCapture->capture();
            }
        }
        return ;
    }
    count--;

    char buf[2048] = {0};
    tcpSocket->read(buf, sizeof(buf));
   // ui->textBrowser->insertPlainText(QString(buf) + "\r\n");
    qDebug() << buf;
    if (QString(buf) == "-1")
    {
        ui->textBrowser->insertPlainText("没有识别到任何物体\r\n");
        return ;
    }

    //将字符串转换为字节流
    QByteArray data(buf);
    //将字节流转换为json文档

    QJsonParseError e;
    QJsonDocument jsonDocu = QJsonDocument::fromJson(data, &e);
    //判断转换是否成功
    if (e.error != QJsonParseError::NoError)
    {
        qDebug() << "json数据出错";
        return;
    }
    //将json文档转换为json对象
    QJsonObject jsonObj = jsonDocu.object();
    //根据json对象中的关键字获取对应的数值
    int cls_idx = jsonObj["cls_idx"].toInt();
    QString cls_name = jsonObj["cls_name"].toString();
    double confidence = jsonObj["confidence"].toDouble();
    double lx = jsonObj["lx"].toDouble();
    double ly = jsonObj["ly"].toDouble();
    double rx = jsonObj["rx"].toDouble();
    double ry = jsonObj["ry"].toDouble();
    //打印得到的数据
    qDebug() << cls_idx << cls_name << confidence << lx << ly << rx << ry;

    //创建一个画家，传入画布（img）
    QPainter painter(&painterImage);
    QPen pen;
    pen.setWidth(3);
    pen.setColor(QColor(255,0,0));//红
    //放入画笔
    painter.setPen(pen);
    //用左上角和右下角的点确定一个矩形
    painter.drawRect(QRectF(QPointF(lx,ly),QPointF(rx,ry)));
    QFont font = painter.font();
    font.setPixelSize(16);
    painter.setFont(font);
    //QString::number(3.14)可以将数字转化成字符串
    painter.drawText(QRectF(QPointF(lx + 5,ly),QPointF(rx,ry)),cls_name + " " + QString::number(confidence));
    painter.end();

    ui->label_2->setPixmap(QPixmap::fromImage(painterImage));

//    if (cameraImageCapture != nullptr && camera != nullptr &&
//            !isAutoCapturing && captureCount < MAX_AUTO_CAPTURE) {

//            isAutoCapturing = true;
//            captureCount++;

//            QTimer::singleShot(1000, this, [=]() {
//                if (camera->state() == QCamera::ActiveState) {
//                    cameraImageCapture->capture();
//                    ui->textBrowser->insertPlainText(
//                        QString("第%1次自动抓拍...\r\n").arg(captureCount)
//                    );
//                }
//                isAutoCapturing = false;
//            });
//        }
//            else if (captureCount >= MAX_AUTO_CAPTURE) {
//            ui->textBrowser->insertPlainText("已达到最大自动抓拍次数\r\n");
//        }
    if (0 == count)
    {
        count = -1;
        if (flag_stop == 0)
        {
            cameraImageCapture->capture();
        }
    }

}

void Home::searchCamera()
{
    cameraInfoList = QCameraInfo::availableCameras();
    for (int i = 0; i < cameraInfoList.size(); ++i)
    {
        qDebug() << cameraInfoList[i].description();
        ui->comboBox->insertItem(i, cameraInfoList[i].description());
    }
}

void Home::on_pushButtonOpenCamera_clicked()
{
    if (camera != NULL)
    {
        camera->stop();
        delete camera;
        camera = NULL;
        delete cameraImageCapture;
        cameraImageCapture = NULL;
    }

    camera = new QCamera(cameraInfoList[ui->comboBox->currentIndex()]);
    camera->setViewfinder(cameraViewFinder);
    cameraViewFinder->resize(ui->widget->size());
    camera->setCaptureMode(QCamera::CaptureVideo);
    camera->start();

    cameraImageCapture = new QCameraImageCapture(camera);
    connect(cameraImageCapture, &QCameraImageCapture::imageCaptured, this, &Home::slotImageCaptured);
}

void Home::slotImageCaptured(int id, const QImage &preview)
{
    Q_UNUSED(id)

    QImage img = preview;
    img = img.scaled(ui->label_2->size(), Qt::IgnoreAspectRatio);
    painterImage = img;

    ui->label_2->setPixmap(QPixmap::fromImage(img));
    img.save("t1.jpg", "JPG", 50);

    QFile imgFile("t1.jpg");
    if (!imgFile.open(QFile::ReadWrite))
    {
        ui->textBrowser->insertPlainText("图片文件打开失败！\r\n");
        return;
    }

    int imgSize = imgFile.size();
    tcpSocket->write((char *)&imgSize, sizeof(imgSize));

//    char buf[1024] = {0};
//    while(1)
//    {
//        int bytes = imgFile.read(buf, sizeof(buf));
//        if (0 == bytes)
//        {
//            imgFile.close();
//            break;
//        }

//        //使用tcp发送数据
//        tcpSocket->write(buf, bytes);
//    }
    QByteArray imgData = imgFile.readAll();
    ui->textBrowser->insertPlainText("图片大小: " + QString::number(imgFile.size()) + "bytes\r\n");
    tcpSocket->write(imgData);
    //udpSocket->writeDatagram(imgData, QHostAddress("127.0.0.1"), 6666);

}

void Home::on_pushButtonCapture_clicked()
{
    flag_stop = 0;
    cameraImageCapture->capture();
}

void Home::slotRecvUdpData()
{
    char buf[2048] = {0};
    udpSocket->readDatagram(buf, sizeof(buf));
   // ui->textBrowser->insertPlainText(QString(buf) + "\r\n");
    qDebug() << buf;
    if (QString(buf) == "-1")
    {
        ui->textBrowser->insertPlainText("没有识别到任何物体\r\n");
        return ;
    }

    //将字符串转换为字节流
    QByteArray data(buf);
    //将字节流转换为json文档

    QJsonParseError e;
    QJsonDocument jsonDocu = QJsonDocument::fromJson(data, &e);
    //判断转换是否成功
    if (e.error != QJsonParseError::NoError)
    {
        qDebug() << "json数据出错";
        return;
    }
    //将json文档转换为json对象
    QJsonObject jsonObj = jsonDocu.object();
    //根据json对象中的关键字获取对应的数值
    int cls_idx = jsonObj["cls_idx"].toInt();
    QString cls_name = jsonObj["cls_name"].toString();
    double confidence = jsonObj["confidence"].toDouble();
    double lx = jsonObj["lx"].toDouble();
    double ly = jsonObj["ly"].toDouble();
    double rx = jsonObj["rx"].toDouble();
    double ry = jsonObj["ry"].toDouble();
    //打印得到的数据
    qDebug() << cls_idx << cls_name << confidence << lx << ly << rx << ry;

    //创建一个画家，传入画布（img）
    QPainter painter(&painterImage);
    QPen pen;
    pen.setWidth(3);
    pen.setColor(QColor(255,0,0));//红
    //放入画笔
    painter.setPen(pen);
    //用左上角和右下角的点确定一个矩形
    painter.drawRect(QRectF(QPointF(lx,ly),QPointF(rx,ry)));
    QFont font = painter.font();
    font.setPixelSize(16);
    painter.setFont(font);
    //QString::number(3.14)可以将数字转化成字符串
    painter.drawText(QRectF(QPointF(lx + 5,ly),QPointF(rx,ry)),cls_name + " " + QString::number(confidence));
    painter.end();

    ui->label_2->setPixmap(QPixmap::fromImage(painterImage));
}


void Home::on_pushButtonClose_clicked()
{
    //udpSocket->writeDatagram(QByteArray("stop"),QHostAddress("127.0.0.1"),6666);
    flag_stop = 1;
}

void Home::connectTcpServer()
{
    tcpSocket->connectToHost("192.168.141.255",8888);
}
