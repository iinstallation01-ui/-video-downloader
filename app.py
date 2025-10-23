from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import yt_dlp
import os
import re
from pathlib import Path

app = Flask(__name__)
CORS(app)

@app.route('/')
def home():
    return send_file('index.html')

DOWNLOAD_FOLDER = 'downloads'
Path(DOWNLOAD_FOLDER).mkdir(exist_ok=True)

def format_duration(seconds):
    if not seconds:
        return "غير متوفر"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes}:{secs:02d}"

def format_filesize(bytes_size):
    if not bytes_size:
        return "غير معروف"
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} TB"

@app.route('/api/video-info', methods=['POST'])
def get_video_info():
    try:
        data = request.json
        url = data.get('url')
        platform = data.get('platform')
        quality = data.get('quality', 'best')
        
        if not url:
            return jsonify({'error': 'الرابط مطلوب'}), 400
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        
        if quality == 'best':
            ydl_opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
        else:
            height = quality.replace('p', '')
            ydl_opts['format'] = f'bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/best[height<={height}][ext=mp4]/best'
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            video_info = {
                'title': info.get('title', 'بدون عنوان'),
                'platform': platform,
                'duration': format_duration(info.get('duration')),
                'thumbnail': info.get('thumbnail'),
                'quality': quality,
                'filesize': format_filesize(info.get('filesize') or info.get('filesize_approx')),
                'uploader': info.get('uploader', 'غير معروف'),
                'view_count': info.get('view_count'),
                'like_count': info.get('like_count'),
                'description': info.get('description', '')[:200] + '...' if info.get('description') else '',
                'url': url,
                'download_url': f'/api/download?url={url}&quality={quality}',
                'filename': f"{info.get('title', 'video')}.mp4"
            }
            
            return jsonify(video_info)
            
    except Exception as e:
        return jsonify({'error': f'خطأ: {str(e)}'}), 500

@app.route('/api/download', methods=['GET'])
def download_video():
    try:
        url = request.args.get('url')
        quality = request.args.get('quality', 'best')
        
        if not url:
            return jsonify({'error': 'الرابط مطلوب'}), 400
        
        filename = f"video_{quality}.mp4"
        output_path = os.path.join(DOWNLOAD_FOLDER, filename)
        
        ydl_opts = {
            'outtmpl': output_path,
            'quiet': True,
            'no_warnings': True,
        }
        
        if quality == 'best':
            ydl_opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
        else:
            height = quality.replace('p', '')
            ydl_opts['format'] = f'bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/best[height<={height}][ext=mp4]/best'
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        return send_file(
            output_path,
            as_attachment=True,
            download_name=filename,
            mimetype='video/mp4'
        )
        
    except Exception as e:
        return jsonify({'error': f'فشل التحميل: {str(e)}'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'running',
        'message': 'السيرفر يعمل بنجاح!'
    })

if __name__ == '__main__':
    print("🚀 السيرفر شغال!")
    print("📍 URL: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
