#include "mainwindow.h"
#include "ui_mainwindow.h"

#include <QDebug>
#include "home.h"

MainWindow::MainWindow(QWidget *parent) ://构造函数
    QMainWindow(parent),
    ui(new Ui::MainWindow)
{
    ui->setupUi(this);
}

MainWindow::~MainWindow()
{
    delete ui;
}

void MainWindow::on_pushButton_clicked()    //信号与槽的通讯机制
{
    QString ip = ui->lineEdit_3->text();
    QString port = ui->lineEdit_4->text();

    qDebug() << ip << port;

    //使用if语句来实现账号密码的验证，使用字符串匹配的方式即可，不使用数据库

    Home *h = new Home(ip, port);
    h->show();
    this->close();
}
