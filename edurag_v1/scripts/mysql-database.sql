show databases;
create database if not exists edurag_db;
use edurag_db;
show tables in edurag_db;

CREATE TABLE IF NOT EXISTS conversations
(
    id         INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL COMMENT '会话ID',
    question   TEXT        NOT NULL COMMENT '用户问题',
    answer     TEXT        NOT NULL COMMENT '系统回答',
    timestamp  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_session_id (session_id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci COMMENT ='对话历史表';

CREATE TABLE IF NOT EXISTS faqs
(
    id         INT AUTO_INCREMENT PRIMARY KEY,
    question   VARCHAR(512) NOT NULL COMMENT '常见问题',
    answer     TEXT         NOT NULL COMMENT '标准答案',
    source     VARCHAR(255) COMMENT '问题来源/学科分类',
    created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci COMMENT ='常见问题及答案表';

INSERT INTO faqs (question, answer, source)
VALUES ('Python中如何定义一个函数？', '在Python中，可以使用`def`关键字来定义函数。例如：`def my_function(): pass`。',
        'python'),
       ('什么是Python的GIL？',
        'GIL，即全局解释器锁（Global Interpreter Lock），是Python解释器中的一个机制，它确保同一时刻只有一个线程在执行Python字节码。',
        'python'),
       ('如何用Java创建线程？', '在Java中，可以通过两种方式创建线程：1.实现`Runnable`接口；2.继承`Thread`类。', 'java'),
       ('Java中的`==`和`equals`方法有什么区别？',
        '`==`用于比较两个对象的内存地址是否相同，而`equals()`方法用于比较两个对象的内容是否相同。', 'java'),
       ('Go语言的goroutine是什么？',
        'Goroutine是Go语言中轻量级的执行线程，由Go运行时管理。它比操作系统线程开销小得多，能实现高并发。', 'go'),
       ('Go语言如何实现并发？',
        'Go语言通过`goroutine`和`channel`来实现并发编程。`goroutine`用于执行并发任务，`channel`用于在`goroutine`之间进行通信。',
        'go'),
       ('黑马程序员的课程有哪些？',
        '黑马程序员提供了多种IT技术课程，包括Java、Python、前端、大数据、人工智能等，详情请访问官网。', '通用'),
       ('黑马程序员的学费是多少？', '学费根据不同的课程和学习模式有所不同，建议直接咨询课程顾问获取最准确的信息。',
        '通用');