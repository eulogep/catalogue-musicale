cmake_minimum_required(VERSION 3.20)
project(MusicCatalog C)

set(CMAKE_C_STANDARD 99)
add_compile_options(-Wall -Wextra -Wpedantic -g)

# Dépendances Linux (WSL)
find_package(PkgConfig REQUIRED)
pkg_check_modules(GTK4 REQUIRED gtk4)
pkg_check_modules(SQLITE3 REQUIRED sqlite3)

# Inclusions (.h)
include_directories(include)

# --- C'EST ICI LA MAGIE ---
# Au lieu de lister les fichiers un par un, on demande à CMake de tous les trouver
file(GLOB_RECURSE SOURCES 
        "src/*.c"
        "src/gui/pages/*c"
)

# Création de l'exécutable avec tous les fichiers trouvés
add_executable(music_catalog ${SOURCES})

# Liaison des bibliothèques
target_link_libraries(music_catalog
        ${GTK4_LIBRARIES}
        ${SQLITE3_LIBRARIES}
        m
)

target_include_directories(music_catalog PUBLIC
        ${GTK4_INCLUDE_DIRS}
        ${SQLITE3_INCLUDE_DIRS}
)

