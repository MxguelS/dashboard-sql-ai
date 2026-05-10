# C.B.D.R-Q.A (dashboard-sql-ai)

> **C**onsultas **B**asadas en **D**atos con **R**espuestas **A**utomáticas

Chatbot que convierte preguntas en lenguaje natural a consultas SQL usando modelos locales de LM Studio. Escribe lo que necesitas saber y obtén resultados directamente desde tu base de datos MySQL.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red)
![MySQL](https://img.shields.io/badge/MySQL-8.0+-orange)
![LM Studio](https://img.shields.io/badge/LM%20Studio-Local-purple)

---

## 🎯 ¿Qué hace?

1. Recibe una pregunta en español (*"Muéstrame los clientes que más compraron"*)
2. Extrae automáticamente el esquema de tu base de datos
3. Usa un modelo de LM Studio (Qwen/OneSQL) para generar SQL
4. Ejecuta la consulta de forma segura
5. Muestra los resultados en una tabla interactiva

**Todo corre localmente** — sin enviar datos a APIs externas.

---

## 🚀 Inicio rápido

### Requisitos

- Python 3.9+
- MySQL Server
- [LM Studio](https://lmstudio.ai/) con un modelo descargado (ej: Qwen2.5-Coder-7B)

### Instalación

```bash
git clone https://github.com/MxguelS/dashboard-sql-ai.git
cd cbdr-qa
pip install -r requirements.txt
```

### Configuración

1. Abre `modules/config.py` y completa:
```python
LM_STUDIO_API_URL = "El host local que te da LM"
LM_STUDIO_MODEL   = "Qwen2.5-Coder-7B-Instruct" #Modelo que utilice yo
```

2. En LM Studio: carga el modelo y activa el servidor local (Settings → Enable Local Inference Server)

3. Ejecuta la app:
```bash
streamlit run app.py
```
## 📸 Preview

![App Screenshot](assets/demo.png)

### Uso

1. Conecta tu base de datos MySQL (host, usuario, contraseña)
2. Conecta LM Studio (botón "Probar conexión")
3. Empieza a preguntar

---

## 🔒 Seguridad

- Por defecto solo permite consultas `SELECT`
- Bloquea palabras peligrosas (`DROP`, `TRUNCATE`, `EXEC`)
- Puedes habilitar `INSERT` o `ALTER` manualmente desde la interfaz

---

## 📁 Estructura

```
dashboard-sql-ai/
├── app.py                 # Punto de entrada
├── modules/
│   ├── database.py        # Conexión MySQL
│   ├── lm_estudio.py      # Generación de SQL con IA
│   ├── esquema_extraccion.py  # Extrae estructura de la DB
│   ├── sql_validator.py   # Seguridad
│   └── config.py          # Configuración
└── ui/
    ├── barra_lateral.py   # Panel de conexiones
    └── main_panel.py      # Chat principal
```

---

## 🛠️ Tecnologías

- **Frontend**: Streamlit
- **Backend**: Python
- **Base de datos**: MySQL
- **IA Local**: LM Studio + Qwen

---


## 📄 Licencia

MIT

---

##  Support

If you like this project, consider giving it a star :)