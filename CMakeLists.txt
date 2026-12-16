cmake_minimum_required(VERSION 3.20)
project(MusicCatalog C)

set(CMAKE_C_STANDARD 99)
add_compile_options(-Wall -Wextra -Wpedantic -g)

# Dépendances Linux (WSL)
find_package(PkgConfig REQUIRED)
pkg_check_modules(GTK4 REQUIRED gtk4)
pkg_check_modules(SQLITE3 REQUIRED sqlite3)
pkg_check_modules(MPG123 REQUIRED libmpg123)
pkg_check_modules(SNDFILE REQUIRED sndfile)

# Inclusions (.h)
include_directories(include)

# --- C'EST ICI LA MAGIE ---
# Au lieu de lister les fichiers un par un, on demande à CMake de tous les trouver
file(GLOB_RECURSE SOURCES 
        "src/*.c"
        "src/gui/pages/*c"
)

# simulation_db.c est un bouchon de test qui redéfinit db_init/db_close (exclu comme dans la commande gcc du README)
list(FILTER SOURCES EXCLUDE REGEX ".*/src/simulation_db\\.c$")

# Thème de l'interface (style.css) embarqué dans le binaire via GResource :
# l'appli trouve son thème quel que soit le dossier d'où on la lance.
find_program(GLIB_COMPILE_RESOURCES glib-compile-resources REQUIRED)
set(ROSE_GRESOURCE_XML ${CMAKE_SOURCE_DIR}/src/gui/rose.gresource.xml)
set(ROSE_GRESOURCE_C ${CMAKE_BINARY_DIR}/rose_resources.c)
add_custom_command(
        OUTPUT ${ROSE_GRESOURCE_C}
        COMMAND ${GLIB_COMPILE_RESOURCES} --target=${ROSE_GRESOURCE_C}
                --sourcedir=${CMAKE_SOURCE_DIR}/src/gui --generate-source
                ${ROSE_GRESOURCE_XML}
        DEPENDS ${ROSE_GRESOURCE_XML} ${CMAKE_SOURCE_DIR}/src/gui/style.css
                ${CMAKE_SOURCE_DIR}/src/gui/logo-mark.svg
                ${CMAKE_SOURCE_DIR}/src/gui/icons/hicolor/scalable/apps/rose.svg
        COMMENT "Compilation des ressources de l'interface (thème Rose)"
)

# Création de l'exécutable avec tous les fichiers trouvés
add_executable(music_catalog ${SOURCES} ${ROSE_GRESOURCE_C})

# Liaison des bibliothèques
target_link_libraries(music_catalog
        ${GTK4_LIBRARIES}
        ${SQLITE3_LIBRARIES}
        ${MPG123_LIBRARIES}
        ${SNDFILE_LIBRARIES}
        m
)

target_include_directories(music_catalog PUBLIC
        ${GTK4_INCLUDE_DIRS}
        ${SQLITE3_INCLUDE_DIRS}
        ${MPG123_INCLUDE_DIRS}
        ${SNDFILE_INCLUDE_DIRS}
)

# --- Tests automatisés (CTest) ---
enable_testing()

add_executable(test_lecteur tests/test_lecteur.c src/audio/lecteur.c)
target_include_directories(test_lecteur PRIVATE ${MPG123_INCLUDE_DIRS})
target_link_libraries(test_lecteur ${MPG123_LIBRARIES} m)
add_test(NAME lecteur COMMAND test_lecteur)

add_executable(test_metadata tests/test_metadata.c src/metadata.c)
target_include_directories(test_metadata PRIVATE ${MPG123_INCLUDE_DIRS} ${SNDFILE_INCLUDE_DIRS})
target_link_libraries(test_metadata ${MPG123_LIBRARIES} ${SNDFILE_LIBRARIES})
add_test(NAME metadata_tags COMMAND test_metadata ${CMAKE_SOURCE_DIR}/tests/fixtures/sine_tagged.wav)
set_tests_properties(metadata_tags PROPERTIES PASS_REGULAR_EXPRESSION "Rose Fixture")

file(GLOB DATABASE_SOURCES "src/database/*.c")
add_executable(test_scan tests/test_scan.c src/files.c src/metadata.c ${DATABASE_SOURCES})
target_include_directories(test_scan PRIVATE ${MPG123_INCLUDE_DIRS} ${SNDFILE_INCLUDE_DIRS} ${SQLITE3_INCLUDE_DIRS})
target_link_libraries(test_scan ${MPG123_LIBRARIES} ${SNDFILE_LIBRARIES} ${SQLITE3_LIBRARIES})
add_test(NAME scan_dossier COMMAND test_scan ${CMAKE_SOURCE_DIR}/tests/fixtures)
set_tests_properties(scan_dossier PROPERTIES PASS_REGULAR_EXPRESSION "Rose Fixture")
