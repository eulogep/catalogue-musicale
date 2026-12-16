# 🎵 Music Catalog - Technical Challenge

Welcome to **Rose**, our music catalog management application developed as part of our technical challenge.

## 👥 Authors
*   **Helle Carmelle**
*   **Rivrin Clement**

## 🚀 The Project
This project is a desktop application developed in **C** using **GTK 4**. It allows users to manage their local music library with a modern and fluid interface for importing, organizing, and listening to music.

### Key Features
*   **Music Library**: Comprehensive view of songs, albums, and artists.
*   **Smart Import**: Import audio files (MP3, WAV, FLAC, OGG) with automatic metadata extraction (Title, Artist, Year, Genre).
*   **Database**: Robust data persistence using SQLite (relational management of Artists / Albums / Genres).
*   **Playlists**: Create and manage playlists, shuffle play support.
*   **Audio Player**: Integrated player with playback controls (Play, Pause, Next, Previous) and progress bar.
*   **Lyrics**: Support for attaching lyrics files linked to music tracks.
*   **Folder Scanner**: Recursive directory scanning to automatically import entire music collections.

## 🛠️ Tech Stack
*   **Language**: C
*   **GUI Framework**: GTK 4
*   **Database**: SQLite 3
*   **Audio & Metadata**: `libmpg123`, `libsndfile`
*   **Build System**: GCC / Makefile (or manual command)

## 📦 Installation & Usage

### Prerequisites (Linux)
Ensure you have the necessary dependencies installed:
```bash
sudo apt install libgtk-4-dev libsqlite3-dev libmpg123-dev libsndfile1-dev
```

### Build
Run the following command at the project root to compile:
```bash
gcc src/main.c src/files.c src/metadata.c src/database/*.c src/audio/lecteur.c src/utils.c src/services/*.c src/models/*.c src/app_context.c src/gui/window.c src/gui/pages/*.c src/gui/pages/library/*.c src/gui/dialogs/*.c -o bin/app_interface -Iinclude $(pkg-config --cflags --libs gtk4) -lsndfile -lmpg123 -lsqlite3 -Wall
```

### Run
Launch the application:
```bash
./bin/app_interface
```

## 🏗️ Architecture

The project follows a **modular MVC-inspired architecture** with clear separation of concerns:

### Directory Structure
```
catalog_musicale-clement/
├── src/
│   ├── gui/              # User Interface Layer
│   │   ├── window.c      # Main window
│   │   ├── pages/        # Application pages
│   │   └── dialogs/      # Modal dialogs
│   ├── database/         # Data Access Layer (DAO)
│   │   ├── db_manager.c  # Database initialization
│   │   ├── dao_musique.c # Music operations
│   │   ├── dao_playlist.c
│   │   ├── dao_genre.c
│   │   └── dao_paroles.c
│   ├── audio/            # Audio Engine
│   │   └── lecteur.c     # Playback control
│   ├── services/         # Business Logic
│   │   └── metadata.c    # Metadata extraction
│   └── models/           # Data Models
├── include/              # Header files
└── shema.sql            # Database schema
```

### Key Components
*   **GUI Layer**: GTK 4-based interface with responsive design
*   **DAO Layer**: Clean abstraction for database operations
*   **Audio Engine**: Manages playback queue, shuffle, and controls
*   **Metadata Service**: Extracts ID3 tags and audio properties

## 🎯 Technical Highlights

### Database Design
- **Normalized schema** with proper foreign key constraints
- **Relational integrity** between Artists, Albums, Genres, and Music
- **Linked-list structure** for synchronized lyrics lines
- **Duplicate detection** to prevent re-importing the same files

### Audio Processing
- **Multi-format support**: MP3 (via mpg123), WAV/FLAC/OGG (via libsndfile)
- **Automatic metadata extraction** from ID3v2 tags
- **Queue management** with shuffle and sequential playback

### User Experience
- **Modern GTK 4 interface** with native look and feel
- **Responsive design** with scrollable lists and search
- **Modal dialogs** for focused user interactions
- **Real-time updates** when adding music or creating playlists

## 📋 Features Roadmap

### ✅ Implemented
- [x] Music library browsing
- [x] Playlist creation and management
- [x] Audio playback with controls
- [x] Metadata extraction and editing
- [x] Genre categorization
- [x] Lyrics support
- [x] Folder scanning

### 🔜 Future Enhancements
- [ ] Album artwork display
- [ ] Advanced search and filtering
- [ ] Equalizer and audio effects
- [ ] Export playlists (M3U/PLS)
- [ ] Music statistics and analytics
- [ ] Dark mode theme

## 🧪 Testing

The application has been tested with:
- Various audio formats (MP3, WAV, FLAC, OGG)
- Large music libraries (1000+ tracks)
- Different metadata encodings
- Playlist operations (create, delete, shuffle)

## 📝 Database Schema

The application uses a relational SQLite database with the following main tables:
- `Artiste`: Artist information
- `Album`: Album metadata
- `Genre`: Music genres
- `Musique`: Individual tracks with foreign keys
- `Playlist`: User-created playlists
- `MaillonPlaylist`: Playlist-track associations
- `Paroles`: Lyrics metadata
- `LigneParole`: Individual lyric lines (linked list)

## 🤝 Contributing

This project was developed as part of a technical challenge. For questions or suggestions, please contact the authors.

## 📄 License

Copyright (C) 2026 Euloge Mabiala.

This program is free software: you can redistribute it and/or modify it under the terms of the
GNU General Public License as published by the Free Software Foundation, either version 3 of the
License, or (at your option) any later version. See [LICENSE](LICENSE).

Third-party components keep their own licences (see `docs/MUSIC_TOOLS_REGISTRY.json`).
Audio content is **not** covered by this licence: see `docs/SOURCE_REGISTRY.md`.

---

**Challenge Submission** | Developed with ❤️ using C and GTK 4
