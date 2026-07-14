#ifndef HOME_H
#define HOME_H

#include <QMainWindow>

#include <QCamera>
#include <QCameraInfo>
#include <QCameraViewfinder>
#include <QCameraImageCapture>

#include <qfile>
#include <QTextCursor>
#include <QUdpSocket>

#include <QJsonDocument>
#include <QJsonParseError>
#include <QJsonObject>
#include <QJsonArray>

#include <QPainter>

#include <QTcpSocket>
#include <QTimer>

#include <QSerialPort>
#include <QSerialPortInfo>



namespace Ui {
class Home;
}

class Home : public QMainWindow
{
    Q_OBJECT

public:
    explicit Home(QString ip, QString port, QWidget *parent = 0);
    void searchCamera();

    ~Home();

public slots:
    void slotImageCaptured(int id,const QImage &preview);

    void slotRecvUdpData();

    void connectTcpServer();

    void slotRecvTcpData();

    void serialIint();

private slots:

    void on_pushButtonOpenCamera_clicked();

    void on_pushButtonCapture_clicked();

    void on_pushButtonClose_clicked();

private:
    Ui::Home *ui;

    QCamera *camera;
    QList<QCameraInfo> cameraInfoList;
    QCameraViewfinder *cameraViewFinder;
    QCameraImageCapture *cameraImageCapture;

    QUdpSocket *udpSocket;
    QImage painterImage;

    QTcpSocket *tcpSocket;

    QSerialPort *serial;
    QList<QSerialPortInfo> serialInfoList;
//    bool isAutoCapturing = false;
//    int captureCount = 0;
//    const int MAX_AUTO_CAPTURE = 10;

    int count;
    int flag_stop;
};

#endif // HOME_H
