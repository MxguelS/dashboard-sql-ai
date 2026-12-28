-- Datos de ejemplo (tienda). Incluye una tabla usuarios con
-- password_hash para comprobar que la política la bloquea.
CREATE TABLE clientes (
    cliente_id INT PRIMARY KEY AUTO_INCREMENT,
    nombre VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL,
    pais VARCHAR(60) NOT NULL
);
CREATE TABLE productos (
    producto_id INT PRIMARY KEY AUTO_INCREMENT,
    nombre VARCHAR(160) NOT NULL,
    categoria VARCHAR(60) NOT NULL,
    precio DECIMAL(10, 2) NOT NULL
);
CREATE TABLE pedidos (
    pedido_id INT PRIMARY KEY AUTO_INCREMENT,
    cliente_id INT NOT NULL,
    fecha DATE NOT NULL,
    total DECIMAL(12, 2) NOT NULL,
    FOREIGN KEY (cliente_id) REFERENCES clientes (cliente_id)
);
CREATE TABLE pedido_items (
    pedido_id INT NOT NULL,
    producto_id INT NOT NULL,
    cantidad INT NOT NULL,
    PRIMARY KEY (pedido_id, producto_id),
    FOREIGN KEY (pedido_id) REFERENCES pedidos (pedido_id),
    FOREIGN KEY (producto_id) REFERENCES productos (producto_id)
);
CREATE TABLE usuarios (
    usuario_id INT PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(160) NOT NULL,
    password_hash VARCHAR(255) NOT NULL
);

INSERT INTO clientes (nombre, email, pais) VALUES
    ('Ana Torres', 'ana@example.com', 'Panamá'),
    ('Luis Prado', 'luis@example.com', 'Colombia'),
    ('María León', 'maria@example.com', 'México');
INSERT INTO productos (nombre, categoria, precio) VALUES
    ('Audífonos X200', 'Audio', 79.99),
    ('Teclado mecánico K87', 'Gaming', 119.50),
    ('Lámpara Nórdica', 'Hogar', 45.00),
    ('Bicicleta urbana', 'Deporte', 389.00);
INSERT INTO pedidos (cliente_id, fecha, total) VALUES
    (1, '2026-10-05', 199.48),
    (2, '2026-11-12', 119.50),
    (3, '2026-12-03', 468.99),
    (1, '2026-12-20', 79.99);
INSERT INTO pedido_items VALUES (1, 1, 1), (1, 2, 1), (2, 2, 1), (3, 4, 1), (3, 1, 1), (4, 1, 1);
INSERT INTO usuarios (email, password_hash) VALUES
    ('admin@example.com', 'demo-hash-no-real');
