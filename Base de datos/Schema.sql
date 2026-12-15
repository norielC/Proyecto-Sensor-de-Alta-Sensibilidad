CREATE DATABASE IF NOT EXISTS centinela CHARACTER SET utf8mb4;
USE centinela;

-- Lecturas del sensor (incluye dispositivo, timestamp, variable, valor y unidad)
CREATE TABLE IF NOT EXISTS lecturas (
  id INT AUTO_INCREMENT PRIMARY KEY,
  dispositivo VARCHAR(50) NOT NULL,
  fecha_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  variable VARCHAR(50) NOT NULL,
  valor FLOAT NOT NULL,
  unidad VARCHAR(20) NOT NULL,
  estado VARCHAR(20)
);

-- Incidentes de ruido crítico sostenido
CREATE TABLE IF NOT EXISTS eventos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  dispositivo VARCHAR(50) NOT NULL,
  fecha_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  nivel_maximo FLOAT NOT NULL,
  alerta_enviada BOOLEAN DEFAULT FALSE
);