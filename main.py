# -*- coding: utf-8 -*-

import sys
import os
import json
import subprocess
import webbrowser

parent_folder_path = os.path.abspath(os.path.dirname(__file__))
sys.path.append(parent_folder_path)
sys.path.append(os.path.join(parent_folder_path, 'lib'))
sys.path.append(os.path.join(parent_folder_path, 'plugin'))

from flowlauncher import FlowLauncher
import requests

SETTINGS_PATH = os.path.join(parent_folder_path, 'settings.json')
ICON = 'Images/app.png'
ICON_KEY = 'IcoPath'

DEFAULTS = {
    'api_base':      'http://127.0.0.1:8642',
    'api_key':       '',
    'model':         'hermes-agent',
    'webui_url':     'http://127.0.0.1:8787',
    'dashboard_url': 'http://127.0.0.1:9119',
    'max_tokens':    1024,
    'system_prompt': 'You are a helpful assistant. Be concise.',
    'timeout':       60,
}


def load_settings() -> dict:
    cfg = dict(DEFAULTS)
    if os.path.exists(SETTINGS_PATH):
        with open(SETTINGS_PATH, 'r', encoding='utf-8') as f:
            cfg.update(json.load(f))
    return cfg


def _auth_headers(cfg: dict) -> dict:
    headers = {'Content-Type': 'application/json'}
    if cfg.get('api_key'):
        headers['Authorization'] = f"Bearer {cfg['api_key']}"
    return headers


# ── API calls ────────────────────────────────────────────────────────────────

def chat(messages: list, cfg: dict) -> str:
    """OpenAI-compatible chat completions (non-streaming)."""
    url = cfg['api_base'].rstrip('/') + '/v1/chat/completions'
    payload = {
        'model':      cfg['model'],
        'messages':   messages,
        'max_tokens': cfg['max_tokens'],
        'stream':     False,
    }
    resp = requests.post(url, headers=_auth_headers(cfg), json=payload,
                         timeout=cfg['timeout'])
    resp.raise_for_status()
    return resp.json()['choices'][0]['message']['content'].strip()


def ask(question: str, cfg: dict) -> str:
    return chat([{'role': 'user', 'content': question}], cfg)


def health_check(cfg: dict) -> dict:
    """GET /health — returns raw JSON. Falls back to /v1/models."""
    base = cfg['api_base'].rstrip('/')
    try:
        r = requests.get(f"{base}/health", headers=_auth_headers(cfg), timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception:
        r = requests.get(f"{base}/v1/models", headers=_auth_headers(cfg), timeout=5)
        r.raise_for_status()
        return r.json()


# ── helpers ──────────────────────────────────────────────────────────────────

def copy_to_clipboard(text: str):
    subprocess.run(
        ['powershell', '-NonInteractive', '-Command',
         f'Set-Clipboard -Value {json.dumps(text)}'],
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def get_clipboard() -> str:
    result = subprocess.run(
        ['powershell', '-NonInteractive', '-Command', 'Get-Clipboard'],
        capture_output=True, text=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return result.stdout.strip()


def balloon(title: str, body: str):
    """Non-blocking Windows balloon notification via NotifyIcon."""
    t = title.replace("'", "''")
    b = body[:250].replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Information; "
        "$n.Visible = $true; "
        f"$n.ShowBalloonTip(6000, '{t}', '{b}', 'Info'); "
        "Start-Sleep -Seconds 6; $n.Dispose()"
    )
    subprocess.Popen(
        ['powershell', '-NonInteractive', '-Command', script],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def result(title, subtitle, method=None, params=None):
    r = {'Title': title, 'SubTitle': subtitle, ICON_KEY: ICON}
    if method:
        r['JsonRPCAction'] = {'method': method, 'parameters': params or []}
    return r


# ── plugin ───────────────────────────────────────────────────────────────────

class HermesPlugin(FlowLauncher):

    def query(self, query: str):
        q = query.strip()
        cfg = load_settings()

        # Empty query → show status + shortcuts
        if not q:
            return [
                result(
                    'Hermes Agent',
                    f"modelo: {cfg['model']}  ·  {cfg['api_base']}  ·  Enter → estado",
                    method='check_status',
                ),
                result(
                    'Preguntar sobre el portapapeles',
                    'Envía el contenido del portapapeles a Hermes',
                    method='ask_clipboard',
                ),
                result(
                    'Abrir WebUI',
                    cfg['webui_url'],
                    method='open_webui',
                ),
                result(
                    'Abrir Dashboard',
                    cfg['dashboard_url'],
                    method='open_dashboard',
                ),
            ]

        # Query entered → primary action + extras
        return [
            result(
                f'Preguntar a Hermes: {q}',
                'Enter → consultar y copiar respuesta al portapapeles',
                method='ask_hermes',
                params=[q],
            ),
            result(
                'Preguntar sobre el portapapeles',
                'Usa el portapapeles como contexto junto a tu consulta',
                method='ask_hermes_with_clipboard',
                params=[q],
            ),
            result(
                'Abrir WebUI',
                cfg['webui_url'],
                method='open_webui',
            ),
        ]

    def context_menu(self, data):
        query = data[0] if data else ''
        return [
            result('Copiar consulta', query,      method='copy_text', params=[query]),
            result('Abrir WebUI',    '',           method='open_webui'),
            result('Abrir Dashboard','',           method='open_dashboard'),
            result('Comprobar estado','',          method='check_status'),
        ]

    # ── actions ──────────────────────────────────────────────────────────────

    def ask_hermes(self, query: str):
        cfg = load_settings()
        try:
            answer = ask(query, cfg)
            copy_to_clipboard(answer)
            balloon('Hermes ✓  (copiado)', answer)
        except requests.exceptions.ConnectionError:
            balloon('Hermes — sin conexión',
                    f"No se puede alcanzar {cfg['api_base']}")
        except requests.exceptions.HTTPError as e:
            balloon(f'Hermes — HTTP {e.response.status_code}', str(e)[:200])
        except requests.exceptions.Timeout:
            balloon('Hermes — timeout', f"Sin respuesta en {cfg['timeout']}s")
        except Exception as e:
            balloon('Hermes — error', str(e)[:200])

    def ask_clipboard(self):
        cfg = load_settings()
        clip = get_clipboard()
        if not clip:
            balloon('Hermes', 'El portapapeles está vacío')
            return
        try:
            answer = ask(clip, cfg)
            copy_to_clipboard(answer)
            balloon('Hermes ✓  (copiado)', answer)
        except Exception as e:
            balloon('Hermes — error', str(e)[:200])

    def ask_hermes_with_clipboard(self, query: str):
        cfg = load_settings()
        clip = get_clipboard()
        messages = []
        if clip:
            messages.append({
                'role': 'user',
                'content': f"Contexto del portapapeles:\n{clip}",
            })
            messages.append({'role': 'assistant', 'content': 'Entendido.'})
        messages.append({'role': 'user', 'content': query})
        try:
            answer = chat(messages, cfg)
            copy_to_clipboard(answer)
            balloon('Hermes ✓  (copiado)', answer)
        except Exception as e:
            balloon('Hermes — error', str(e)[:200])

    def check_status(self):
        cfg = load_settings()
        try:
            data = health_check(cfg)
            version  = data.get('version', '?')
            sessions = data.get('sessions', data.get('data', '?'))
            balloon(
                f'Hermes — conectado  (v{version})',
                f"sesiones: {sessions}  ·  modelo: {cfg['model']}",
            )
        except requests.exceptions.ConnectionError:
            balloon('Hermes — sin conexión',
                    f"No se puede alcanzar {cfg['api_base']}")
        except requests.exceptions.HTTPError as e:
            balloon(f'Hermes — HTTP {e.response.status_code}', str(e)[:200])
        except Exception as e:
            balloon('Hermes — error estado', str(e)[:200])

    def open_webui(self):
        webbrowser.open(load_settings()['webui_url'])

    def open_dashboard(self):
        webbrowser.open(load_settings()['dashboard_url'])

    def copy_text(self, text: str):
        copy_to_clipboard(text)


if __name__ == '__main__':
    HermesPlugin()
