from flask import Flask, request, send_file, jsonify
import yt_dlp
import os
import shutil
import uuid

app = Flask(__name__)

# Папка для временного хранения скачанных треков
DOWNLOAD_DIR = "downloads"
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

@app.route('/download', methods=['POST'])
def download():
    data = request.json
    url = data.get('url')
    
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    # Уникальный ID для этого скачивания, чтобы файлы разных юзеров не путались
    task_id = str(uuid.uuid4())
    output_template = f"{DOWNLOAD_DIR}/{task_id}/%(title)s.%(ext)s"

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': output_template,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }, {
            'key': 'EmbedThumbnail',
        }, {
            'key': 'FFmpegMetadata',
        }],
        'writethumbnail': True,
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            # Путь к итоговому файлу (после конвертации в mp3)
            raw_path = ydl.prepare_filename(info)
            mp3_path = os.path.splitext(raw_path)[0] + ".mp3"

            if os.path.exists(mp3_path):
                # Отправляем файл пользователю
                response = send_file(mp3_path, as_attachment=True)
                # Важно: после отправки нужно бы удалить файл, но send_file 
                # блокирует его. Для простоты на бесплатных хостингах 
                # файлы обычно чистятся сами при перезагрузке контейнера.
                return response
            else:
                return jsonify({"error": "File conversion failed"}), 500

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Render или Railway сами назначат PORT
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)