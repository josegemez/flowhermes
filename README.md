# Flow Launcher - Hermes Agent Plugin

Consulta tu agente Hermes directamente desde Flow Launcher.

## Requisitos

- Flow Launcher instalado
- Contenedor `hermes agent` corriendo (API OpenAI-compatible)
- Python 3.x

## Instalación manual

1. Copia esta carpeta a:
   ```
   %APPDATA%\FlowLauncher\Plugins\HermesAgent-1.0.0\
   ```

2. Genera el ícono:
   ```
   cd %APPDATA%\FlowLauncher\Plugins\HermesAgent-1.0.0
   python create_icon.py
   ```

3. Instala dependencias:
   ```
   pip install -r requirements.txt
   ```

4. Reinicia Flow Launcher.

## Configuración

Edita `settings.json` con los datos de tu contenedor:

| Campo | Default | Descripción |
|-------|---------|-------------|
| `api_base` | `http://localhost:11434` | URL base del agente Hermes |
| `model` | `hermes` | Nombre del modelo |
| `webui_url` | `http://localhost:3000` | URL del WebUI |
| `max_tokens` | `1024` | Máximo de tokens en la respuesta |
| `system_prompt` | `You are a helpful assistant...` | Prompt de sistema |
| `timeout` | `30` | Timeout en segundos |

### Ajusta el endpoint según tu setup

| Setup | `api_base` |
|-------|-----------|
| Ollama | `http://localhost:11434` |
| llama.cpp server | `http://localhost:8080` |
| Open WebUI | `http://localhost:3000` |
| Docker (desde host) | `http://localhost:<puerto_expuesto>` |

## Uso

En Flow Launcher escribe:

```
hermes <tu consulta>
```

- **Enter** → envía la consulta a Hermes y copia la respuesta al portapapeles
- **Shift+Enter / clic en segundo resultado** → abre el WebUI en el navegador
- Sin texto → muestra info del modelo configurado

## Estructura

```
HermesAgent-1.0.0/
├── main.py          # Lógica del plugin
├── plugin.json      # Manifiesto de Flow Launcher
├── settings.json    # Configuración del endpoint
├── requirements.txt # Dependencias Python
├── create_icon.py   # Genera el ícono PNG
└── Images/
    └── app.png      # Ícono (generado por create_icon.py)
```
