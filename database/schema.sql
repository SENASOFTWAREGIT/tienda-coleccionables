-- ============================================================
--  El Restaurante de Mamá — Sistema de citas / reservas
--  Esquema relacional (MySQL 5.7+ / MariaDB 10.4+)
-- ============================================================

CREATE DATABASE IF NOT EXISTS `citas_el_restaurante_de_mama`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `citas_el_restaurante_de_mama`;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS `reserva_detalle`;
DROP TABLE IF EXISTS `reservas`;
DROP TABLE IF EXISTS `platos`;
DROP TABLE IF EXISTS `categorias`;
DROP TABLE IF EXISTS `mesas`;
DROP TABLE IF EXISTS `usuarios`;
SET FOREIGN_KEY_CHECKS = 1;

-- ------------------------------------------------------------
-- Usuarios: un solo login para los dos roles (admin / cliente)
-- ------------------------------------------------------------
CREATE TABLE `usuarios` (
  `id`            INT AUTO_INCREMENT PRIMARY KEY,
  `nombre`        VARCHAR(120)  NOT NULL,
  `email`         VARCHAR(150)  NOT NULL,
  `telefono`      VARCHAR(30)   DEFAULT NULL,
  `password_hash` VARCHAR(255)  NOT NULL,
  `rol`           ENUM('admin','cliente') NOT NULL DEFAULT 'cliente',
  `activo`        TINYINT(1)    NOT NULL DEFAULT 1,
  `creado_en`     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY `uq_usuarios_email` (`email`),
  KEY `ix_usuarios_rol` (`rol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------
-- Catálogo: categorías y platos (los platos llevan imagen)
-- ------------------------------------------------------------
CREATE TABLE `categorias` (
  `id`          INT AUTO_INCREMENT PRIMARY KEY,
  `nombre`      VARCHAR(80)  NOT NULL,
  `descripcion` VARCHAR(255) DEFAULT NULL,
  `activo`      TINYINT(1)   NOT NULL DEFAULT 1,
  UNIQUE KEY `uq_categorias_nombre` (`nombre`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `platos` (
  `id`           INT AUTO_INCREMENT PRIMARY KEY,
  `categoria_id` INT           NOT NULL,
  `nombre`       VARCHAR(120)  NOT NULL,
  `descripcion`  TEXT          DEFAULT NULL,
  `precio`       DECIMAL(10,2) NOT NULL,
  `imagen`       VARCHAR(255)  DEFAULT NULL,
  `disponible`   TINYINT(1)    NOT NULL DEFAULT 1,
  `creado_en`    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY `ix_platos_categoria` (`categoria_id`),
  KEY `ix_platos_disponible` (`disponible`),
  CONSTRAINT `fk_platos_categoria`
    FOREIGN KEY (`categoria_id`) REFERENCES `categorias` (`id`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------
-- Mesas disponibles para asignar a una cita
-- ------------------------------------------------------------
CREATE TABLE `mesas` (
  `id`        INT AUTO_INCREMENT PRIMARY KEY,
  `numero`    VARCHAR(20) NOT NULL,
  `capacidad` INT         NOT NULL DEFAULT 4,
  `ubicacion` VARCHAR(80) DEFAULT NULL,
  `activa`    TINYINT(1)  NOT NULL DEFAULT 1,
  UNIQUE KEY `uq_mesas_numero` (`numero`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------
-- Reservas (citas) y su detalle de platos pre-ordenados
-- ------------------------------------------------------------
CREATE TABLE `reservas` (
  `id`            INT AUTO_INCREMENT PRIMARY KEY,
  `usuario_id`    INT  NOT NULL,
  `mesa_id`       INT  DEFAULT NULL,
  `fecha`         DATE NOT NULL,
  `hora`          TIME NOT NULL,
  `personas`      INT  NOT NULL DEFAULT 2,
  `estado`        ENUM('pendiente','confirmada','cancelada','completada')
                  NOT NULL DEFAULT 'pendiente',
  `notas`         VARCHAR(500)  DEFAULT NULL,
  `total`         DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  `creado_en`     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                   ON UPDATE CURRENT_TIMESTAMP,
  KEY `ix_reservas_usuario` (`usuario_id`),
  KEY `ix_reservas_fecha` (`fecha`),
  KEY `ix_reservas_estado` (`estado`),
  KEY `ix_reservas_mesa` (`mesa_id`),
  CONSTRAINT `fk_reservas_usuario`
    FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_reservas_mesa`
    FOREIGN KEY (`mesa_id`) REFERENCES `mesas` (`id`)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `reserva_detalle` (
  `id`              INT AUTO_INCREMENT PRIMARY KEY,
  `reserva_id`      INT NOT NULL,
  `plato_id`        INT NOT NULL,
  `cantidad`        INT NOT NULL DEFAULT 1,
  `precio_unitario` DECIMAL(10,2) NOT NULL,
  KEY `ix_detalle_reserva` (`reserva_id`),
  KEY `ix_detalle_plato` (`plato_id`),
  CONSTRAINT `fk_detalle_reserva`
    FOREIGN KEY (`reserva_id`) REFERENCES `reservas` (`id`)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_detalle_plato`
    FOREIGN KEY (`plato_id`) REFERENCES `platos` (`id`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
