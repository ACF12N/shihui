-- 拾回 · 校园失物智能协寻平台 MySQL 8 建表脚本
-- 与 SQLAlchemy ORM（app/models）表结构保持一致；字符集 utf8mb4。
-- 用法：mysql -uroot -p < deploy/init.sql

CREATE DATABASE IF NOT EXISTS shihui
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE shihui;

-- 用户表（合规：不存明文学号，仅存学号哈希）
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(64)  NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    student_no_hash VARCHAR(64)  NOT NULL DEFAULT '',
    nickname        VARCHAR(64)  NOT NULL DEFAULT '',
    role            VARCHAR(20)  NOT NULL DEFAULT 'student',
    credit_score    INT          NOT NULL DEFAULT 100,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_users_username (username),
    KEY idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 失物/拾物双流发布表
CREATE TABLE IF NOT EXISTS items (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT          NOT NULL COMMENT '发布人',
    type        VARCHAR(10)  NOT NULL COMMENT 'lost/found',
    category    VARCHAR(50)  NOT NULL DEFAULT '',
    brand       VARCHAR(50)  NOT NULL DEFAULT '',
    color       VARCHAR(20)  NOT NULL DEFAULT '',
    description TEXT,
    image_path  VARCHAR(255) NULL,
    location    VARCHAR(100) NOT NULL DEFAULT '',
    occurred_at DATETIME     NOT NULL COMMENT '发生时间',
    status      VARCHAR(20)  NOT NULL DEFAULT '待认领' COMMENT '待认领/认领中/已认领/超期入库/已捐赠',
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_items_type (type),
    KEY idx_items_status (status),
    KEY idx_items_user (user_id),
    CONSTRAINT fk_items_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 认领申请表（三问特征问答快照防冒领；删 item 时 claims 跟随）
CREATE TABLE IF NOT EXISTS claims (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    item_id      INT         NOT NULL,
    claimant_id  INT         NOT NULL COMMENT '认领人',
    qa_snapshot  JSON        NULL COMMENT '问答快照',
    proof_image  VARCHAR(255) NULL COMMENT '凭证照片',
    status       VARCHAR(20) NOT NULL DEFAULT 'pending' COMMENT 'pending/rejected/pending_admin/granted',
    created_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_claims_item (item_id),
    KEY idx_claims_claimant (claimant_id),
    KEY idx_claims_status (status),
    CONSTRAINT fk_claims_item FOREIGN KEY (item_id) REFERENCES items (id) ON DELETE CASCADE,
    CONSTRAINT fk_claims_claimant FOREIGN KEY (claimant_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 五维匹配结果表（score >= 0.75 触发双向推送）
CREATE TABLE IF NOT EXISTS matches (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    item_id_lost  INT           NOT NULL,
    item_id_found INT           NOT NULL,
    score         DECIMAL(6,4)  NOT NULL,
    algo_version  VARCHAR(20)   NOT NULL DEFAULT 'v1',
    pushed        TINYINT(1)    NOT NULL DEFAULT 0 COMMENT '是否已推送',
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_matches_lost (item_id_lost),
    KEY idx_matches_found (item_id_found),
    CONSTRAINT fk_matches_lost FOREIGN KEY (item_id_lost) REFERENCES items (id) ON DELETE CASCADE,
    CONSTRAINT fk_matches_found FOREIGN KEY (item_id_found) REFERENCES items (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 站内消息表（push 匹配推送 / system 系统通知）
CREATE TABLE IF NOT EXISTS messages (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    recipient_id INT         NOT NULL,
    type         VARCHAR(20) NOT NULL DEFAULT 'system',
    content      TEXT,
    is_read      TINYINT(1)  NOT NULL DEFAULT 0,
    created_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_messages_recipient (recipient_id),
    CONSTRAINT fk_messages_recipient FOREIGN KEY (recipient_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
