-- schema.sql
CREATE TABLE productos (
    id_codigo VARCHAR(50) PRIMARY KEY,
    nombre VARCHAR(255) NOT NULL,
    codigo_barras VARCHAR(100),
    precio_venta DECIMAL(10,2),
    iva_porcentaje DECIMAL(4,2),
    laboratorio_id INT
);

CREATE TABLE laboratorios (
    id INT PRIMARY KEY,
    nombre VARCHAR(150)
);

CREATE TABLE inventariolotes (
    id INT PRIMARY KEY,
    producto_id_codigo VARCHAR(50),
    fecha_vencimiento DATE,
    cantidad_disponible INT,
    costo_unitario DECIMAL(10,2),
    fecha_ingreso DATETIME,
    sucursal_id INT,
    FOREIGN KEY (producto_id_codigo) REFERENCES productos(id_codigo)
);

CREATE TABLE proveedores (
    id INT PRIMARY KEY,
    nombre VARCHAR(150),
    nit VARCHAR(20),
    telefono VARCHAR(30),
    email VARCHAR(100),
    direccion VARCHAR(255),
    estado VARCHAR(20)
);

CREATE TABLE ventas (
    id INT PRIMARY KEY,
    fecha_venta DATETIME,
    cliente_id INT,
    usuario_id INT,
    monto_total DECIMAL(10,2),
    tipo_pago VARCHAR(30),
    sucursal_id INT
);

CREATE TABLE detalleventa (
    id BIGINT PRIMARY KEY,
    venta_id INT,
    producto_id_codigo VARCHAR(50),
    cantidad INT,
    precio_unitario DECIMAL(10,2),
    FOREIGN KEY (producto_id_codigo) REFERENCES productos(id_codigo),
    FOREIGN KEY (venta_id) REFERENCES ventas(id)
);