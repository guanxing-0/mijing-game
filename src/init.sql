-- ============================================================
-- 《谜境》—— 基于大语言模型的动态剧本生成与对抗推理系统
-- 数据库初始化脚本
-- 执行方式：mysql -uroot -p123456 < init.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS `mijing`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `mijing`;

-- 按依赖顺序重建，便于比赛现场反复初始化
DROP TABLE IF EXISTS `accusation`;
DROP TABLE IF EXISTS `chat_log`;
DROP TABLE IF EXISTS `room`;
DROP TABLE IF EXISTS `user`;

-- ------------------------------------------------------------
-- 1. 用户表
-- ------------------------------------------------------------
CREATE TABLE `user` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `username`      VARCHAR(32)  NOT NULL COMMENT '用户名',
  `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希(pbkdf2_sha256)',
  `role`          ENUM('player','admin') NOT NULL DEFAULT 'player' COMMENT '角色',
  `score`         INT NOT NULL DEFAULT 0 COMMENT '积分',
  `created_at`    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ------------------------------------------------------------
-- 2. 房间表
--    注意：true_culprit 只在服务端参与比对，任何接口都不会下发
-- ------------------------------------------------------------
CREATE TABLE `room` (
  `id`           INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name`         VARCHAR(64) NOT NULL COMMENT '案件名称',
  `background`   TEXT NOT NULL COMMENT '剧本背景',
  `suspects`     JSON NOT NULL COMMENT '嫌疑人列表 [{name, persona}]',
  `true_culprit` VARCHAR(32) NOT NULL COMMENT '真实凶手（严禁下发前端）',
  `status`       ENUM('waiting','playing','finished') NOT NULL DEFAULT 'waiting' COMMENT '房间状态',
  `hint_used`    INT NOT NULL DEFAULT 0 COMMENT '已使用求助次数（全房间共享，上限2）',
  `players`      JSON NOT NULL COMMENT '已加入玩家ID列表',
  `created_by`   INT UNSIGNED NOT NULL COMMENT '创建者(管理员)',
  `created_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_created_by` (`created_by`),
  CONSTRAINT `fk_room_creator` FOREIGN KEY (`created_by`) REFERENCES `user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='房间表';

-- ------------------------------------------------------------
-- 3. 对话日志表
-- ------------------------------------------------------------
CREATE TABLE `chat_log` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `room_id`    INT UNSIGNED NOT NULL,
  `user_id`    INT UNSIGNED NULL COMMENT 'AI/系统消息为 NULL',
  `role`       ENUM('player','ai','system') NOT NULL COMMENT '消息来源',
  `content`    TEXT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_room_log` (`room_id`, `id`),
  CONSTRAINT `fk_chat_room` FOREIGN KEY (`room_id`) REFERENCES `room` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_chat_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话日志表';

-- ------------------------------------------------------------
-- 4. 指认记录表
--    唯一键保证：同房间同玩家只能指认一次
-- ------------------------------------------------------------
CREATE TABLE `accusation` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `room_id`     INT UNSIGNED NOT NULL,
  `user_id`     INT UNSIGNED NOT NULL,
  `target`      VARCHAR(32) NOT NULL COMMENT '被指认的嫌疑人',
  `is_correct`  TINYINT(1) NOT NULL COMMENT '是否命中真凶',
  `score_delta` INT NOT NULL COMMENT '本次积分变化',
  `created_at`  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_room_user` (`room_id`, `user_id`),
  KEY `idx_room` (`room_id`),
  CONSTRAINT `fk_acc_room` FOREIGN KEY (`room_id`) REFERENCES `room` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_acc_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='指认记录表';

-- ------------------------------------------------------------
-- 5. V2.0 增量迁移（已存在的库请手动执行，全新初始化无需执行）
--    为房间表补充“侦探直觉”求助次数字段
-- ------------------------------------------------------------
-- ALTER TABLE `room` ADD COLUMN `hint_used` INT NOT NULL DEFAULT 0 AFTER `status`;
