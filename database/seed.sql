-- ============================================================
--  Datos de demostración para El Restaurante de Mamá
--  Ejecutar DESPUÉS de schema.sql
--
--  Credenciales de demostración (cámbialas antes de publicar):
--    admin@restaurantedemama.com   / admin123
--    cliente@correo.com            / cliente123
-- ============================================================

USE `citas_el_restaurante_de_mama`;

-- ----------------------------------------------------------- usuarios
INSERT INTO `usuarios` (`nombre`, `email`, `telefono`, `password_hash`, `rol`) VALUES
('Administrador', 'admin@restaurantedemama.com', '3001112233',
 'pbkdf2:sha256:600000$bs4QVZLZrC7wYtvt$4506f0b9fb6720231bdc508d7a93b0762dea625c2ccbb13550df4b08f03e5ccb',
 'admin'),
('Laura Gómez', 'cliente@correo.com', '3004445566',
 'pbkdf2:sha256:600000$yDRfOkPUoTRYXYYH$3e79968a449e64aaba02806c94c1729988362267996db6213354d60fa6e81356',
 'cliente'),
('Carlos Ramírez', 'carlos@correo.com', '3007778899',
 'pbkdf2:sha256:600000$yDRfOkPUoTRYXYYH$3e79968a449e64aaba02806c94c1729988362267996db6213354d60fa6e81356',
 'cliente');

-- --------------------------------------------------------- categorías
INSERT INTO `categorias` (`nombre`, `descripcion`) VALUES
('Platos fuertes', 'Los favoritos de la casa, servidos con sopa y jugo'),
('Entradas',       'Para abrir el apetito mientras llega el plato fuerte'),
('Bebidas',        'Jugos naturales y bebidas frías'),
('Postres',        'El cierre dulce de la comida de Mamá');

-- ------------------------------------------------------------- platos
INSERT INTO `platos` (`categoria_id`, `nombre`, `descripcion`, `precio`, `imagen`) VALUES
(1, 'Ajiaco santafereño', 'Sopa de tres papas con pollo, guascas, crema, alcaparras y aguacate.',
    28000, 'img/catalogo/ajiaco.svg'),
(1, 'Bandeja paisa', 'Frijoles, chicharrón, chorizo, carne molida, arroz, huevo, arepa y aguacate.',
    34000, 'img/catalogo/bandeja.svg'),
(1, 'Sancocho de gallina', 'Sancocho tradicional cocinado a fuego lento, con yuca y plátano.',
    30000, 'img/catalogo/sancocho.svg'),
(2, 'Empanadas de carne (x3)', 'Empanadas crocantes de maíz rellenas de carne y papa, con ají.',
    9000,  'img/catalogo/empanadas.svg'),
(2, 'Arepa de choclo con queso', 'Arepa dulce de maíz tierno con queso campesino derretido.',
    11000, 'img/catalogo/arepa.svg'),
(3, 'Limonada de coco', 'Limonada cremosa de coco servida bien fría.',
    9500,  'img/catalogo/limonada.svg'),
(3, 'Jugo de lulo en agua', 'Jugo natural de lulo, sin azúcar añadida.',
    7000,  'img/catalogo/jugo.svg'),
(4, 'Postre de natas', 'Postre casero de natas con pasas y canela.',
    12000, 'img/catalogo/postre.svg');

-- -------------------------------------------------------------- mesas
INSERT INTO `mesas` (`numero`, `capacidad`, `ubicacion`) VALUES
('1', 2, 'Ventana'),
('2', 4, 'Salón principal'),
('3', 4, 'Salón principal'),
('4', 6, 'Terraza'),
('5', 8, 'Salón familiar');

-- ----------------------------------------------------------- reservas
INSERT INTO `reservas` (`usuario_id`, `mesa_id`, `fecha`, `hora`, `personas`, `estado`, `notas`) VALUES
(2, 2, CURDATE(),                        '19:00:00', 4, 'confirmada', 'Celebración de cumpleaños'),
(2, 1, DATE_ADD(CURDATE(), INTERVAL 3 DAY), '13:00:00', 2, 'pendiente',  NULL),
(3, 4, DATE_SUB(CURDATE(), INTERVAL 5 DAY), '20:00:00', 6, 'completada', 'Cena de equipo');

INSERT INTO `reserva_detalle` (`reserva_id`, `plato_id`, `cantidad`, `precio_unitario`) VALUES
(1, 2, 2, 34000), (1, 6, 2, 9500),
(2, 1, 2, 28000),
(3, 3, 4, 30000), (3, 4, 2, 9000), (3, 8, 3, 12000);

UPDATE `reservas` r
SET r.`total` = (
  SELECT COALESCE(SUM(d.`cantidad` * d.`precio_unitario`), 0)
  FROM `reserva_detalle` d WHERE d.`reserva_id` = r.`id`
);
