#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# --- Player de Vídeo Simples para Linux ---
#
# Este script cria um aplicativo de player de vídeo usando Python e GTK.
#
# Para executar este aplicativo, você precisará instalar as dependências corretas.
#
# Em sistemas baseados em Debian/Ubuntu (como o Mint):
# sudo apt update
# sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0
#
# Em sistemas baseados em Fedora:
# sudo dnf install pygobject3 python3-gstreamer1
#
# Depois de instalar, salve este código como 'player.py' e execute no terminal:
# python3 player.py
#

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gst', '1.0')
from gi.repository import Gtk, Gdk, Gst, GLib

import os
import sys
import random
from urllib.parse import quote

class VideoPlayerApp:
    def __init__(self):
        # Inicializa o GStreamer
        Gst.init(None)

        # Configurações da aplicação
        self.app = Gtk.Application(application_id='br.com.gemini.videoplayer')
        self.app.connect('startup', self.on_startup)
        self.app.connect('activate', self.on_activate)

        # Variáveis de estado
        self.main_window = None
        self.player_window = None
        self.video_widget = None
        self.playbin = None
        self.playlist = []
        self.current_video_index = -1
        self.is_playing = False
        self.is_fullscreen = False
        self.is_shuffle = False
        self.slider_update_handler = None
        self.hide_controls_handler = None

    def run(self, argv):
        """ Inicia a aplicação. """
        self.app.run(argv)

    def on_startup(self, app):
        """ Chamado na inicialização da aplicação. """
        # Apenas para configurar coisas que só precisam ser feitas uma vez.
        pass

    def on_activate(self, app):
        """ Chamado quando a aplicação é ativada (iniciada). """
        if not self.main_window:
            self.build_main_ui()
        self.main_window.present()

    def build_main_ui(self):
        """ Constrói a janela principal (seletor de pastas). """
        self.main_window = Gtk.ApplicationWindow(application=self.app, title="Meu Player de Vídeo")
        self.main_window.set_default_size(600, 400)
        self.main_window.set_position(Gtk.WindowPosition.CENTER)
        self.main_window.connect('delete-event', lambda w, e: self.quit_app())

        # Container principal
        self.main_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self.main_window.add(self.main_container)

        # Tela inicial
        self.show_welcome_screen()

        self.main_window.show_all()

    def show_welcome_screen(self):
        """ Mostra a tela inicial para selecionar uma pasta. """
        # Limpa o container
        for widget in self.main_container.get_children():
            self.main_container.remove(widget)

        welcome_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        welcome_box.set_valign(Gtk.Align.CENTER)
        welcome_box.set_halign(Gtk.Align.CENTER)

        title = Gtk.Label(label="Bem-vindo ao Player de Vídeo")
        title.get_style_context().add_class("title-1") # Requer CSS para estilizar

        subtitle = Gtk.Label(label="Selecione uma pasta para começar a assistir.")
        
        select_button = Gtk.Button.new_with_label("Selecionar Pasta de Vídeos")
        select_button.connect('clicked', self.on_select_folder_clicked)

        welcome_box.pack_start(title, False, False, 0)
        welcome_box.pack_start(subtitle, False, False, 10)
        welcome_box.pack_start(select_button, False, False, 20)

        self.main_container.pack_start(welcome_box, True, True, 0)
        self.main_container.show_all()

    def on_select_folder_clicked(self, widget):
        """ Abre o diálogo para selecionar uma pasta. """
        dialog = Gtk.FileChooserDialog(
            title="Por favor, escolha uma pasta",
            parent=self.main_window,
            action=Gtk.FileChooserAction.SELECT_FOLDER
        )
        dialog.add_buttons(
            Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
            "Selecionar", Gtk.ResponseType.OK
        )

        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            folder_path = dialog.get_filename()
            print(f"Pasta selecionada no diálogo: {folder_path}") # DEBUG
            self.load_videos_from_folder(folder_path)
        else:
            print("Seleção de pasta cancelada pelo usuário.") # DEBUG
        
        dialog.destroy()

    def load_videos_from_folder(self, path):
        """ Carrega arquivos de vídeo da pasta selecionada e suas subpastas. """
        print(f"--- Iniciando busca na pasta: {path} ---") # DEBUG
        self.playlist = []
        video_extensions = ['.mp4', '.mkv', '.avi', '.webm', '.flv', '.mov']
        
        try:
            for root, dirs, files in os.walk(path):
                print(f"Buscando em: {root}") # DEBUG
                for file in files:
                    if any(file.lower().endswith(ext) for ext in video_extensions):
                        full_path = os.path.join(root, file)
                        print(f"  [VÍDEO ENCONTRADO]: {full_path}") # DEBUG
                        self.playlist.append(full_path)
        except Exception as e:
            print(f"!!! OCORREU UM ERRO AO ACESSAR AS PASTAS: {e} !!!") # DEBUG

        print(f"--- Busca finalizada. Total de vídeos encontrados: {len(self.playlist)} ---") # DEBUG
        
        self.playlist.sort() # Ordena alfabeticamente
        self.display_video_list()

    def display_video_list(self):
        """ Exibe a lista de vídeos encontrados. """
        # Limpa o container
        for widget in self.main_container.get_children():
            self.main_container.remove(widget)

        if not self.playlist:
            # Se nenhum vídeo for encontrado
            self.show_welcome_screen()
            # Adiciona uma mensagem de erro
            msg = Gtk.Label(label="Nenhum vídeo encontrado na pasta selecionada.")
            self.main_container.pack_end(msg, False, False, 10)
            self.main_container.show_all()
            return

        header = Gtk.HeaderBar(title="Sua Biblioteca de Vídeos")
        header.set_show_close_button(True)
        self.main_window.set_titlebar(header)

        # Botão para escolher outra pasta
        change_folder_btn = Gtk.Button.new_from_icon_name("folder-open-symbolic", Gtk.IconSize.BUTTON)
        change_folder_btn.connect('clicked', self.on_select_folder_clicked)
        header.pack_start(change_folder_btn)

        scrolled_window = Gtk.ScrolledWindow()
        scrolled_window.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect("row-activated", self.on_video_selected)

        for i, video_path in enumerate(self.playlist):
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=os.path.basename(video_path), xalign=0)
            label.set_margin_left(10)
            label.set_margin_right(10)
            label.set_margin_top(5)
            label.set_margin_bottom(5)
            row.add(label)
            row.video_index = i # Armazena o índice do vídeo na linha
            self.listbox.add(row)
        
        scrolled_window.add(self.listbox)
        self.main_container.pack_start(scrolled_window, True, True, 0)
        self.main_window.show_all()

    def on_video_selected(self, listbox, row):
        """ Chamado quando um vídeo da lista é clicado. """
        self.current_video_index = row.video_index
        self.open_player_window()

    def open_player_window(self):
        """ Abre a janela do player de vídeo. """
        if self.player_window:
            self.player_window.destroy()

        self.player_window = Gtk.Window(title="Player")
        self.player_window.set_default_size(800, 600)
        self.player_window.set_position(Gtk.WindowPosition.CENTER)
        self.player_window.connect("delete-event", self.on_player_close)
        self.player_window.connect("key-press-event", self.on_key_press)
        self.player_window.connect("motion-notify-event", self.on_mouse_motion)

        # Overlay para colocar controles sobre o vídeo
        overlay = Gtk.Overlay()
        self.player_window.add(overlay)

        # Widget de vídeo
        self.video_widget = Gtk.DrawingArea()
        overlay.add(self.video_widget)

        # Controles do Player
        self.build_player_controls(overlay)
        
        self.player_window.show_all()
        self.controls_box.show() # Mostra os controles inicialmente

        self.setup_playbin()
        self.play_current_video()

    def build_player_controls(self, overlay):
        """ Constrói os botões e slider de controle do player. """
        self.controls_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        self.controls_box.set_valign(Gtk.Align.END)
        self.controls_box.set_halign(Gtk.Align.FILL)
        self.controls_box.get_style_context().add_class("osd") # Adiciona uma classe para estilização (fundo escuro)

        # Slider de progresso
        self.slider = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=None)
        self.slider.set_draw_value(False)
        self.slider.set_hexpand(True)
        self.slider_handler = self.slider.connect("value-changed", self.on_slider_seek)
        
        # Botões
        buttons_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        buttons_box.set_halign(Gtk.Align.CENTER)

        self.play_pause_button = Gtk.Button.new_from_icon_name("media-playback-start-symbolic", Gtk.IconSize.BUTTON)
        self.play_pause_button.connect('clicked', self.toggle_play_pause)

        self.shuffle_button = Gtk.ToggleButton()
        self.shuffle_button.set_icon_name("media-playlist-shuffle-symbolic")
        self.shuffle_button.connect("toggled", self.on_shuffle_toggled)
        self.shuffle_button.set_active(self.is_shuffle)
        
        self.fullscreen_button = Gtk.Button.new_from_icon_name("view-fullscreen-symbolic", Gtk.IconSize.BUTTON)
        self.fullscreen_button.connect('clicked', self.toggle_fullscreen)

        self.time_label = Gtk.Label(label="00:00 / 00:00")

        buttons_box.pack_start(self.play_pause_button, False, False, 5)
        buttons_box.pack_start(self.shuffle_button, False, False, 5)
        buttons_box.pack_end(self.fullscreen_button, False, False, 5)

        self.controls_box.pack_start(self.slider, True, True, 5)
        self.controls_box.pack_start(buttons_box, True, True, 5)
        self.controls_box.pack_start(self.time_label, False, False, 5)
        
        overlay.add_overlay(self.controls_box)
        overlay.set_overlay_pass_through(self.controls_box, True)

    def setup_playbin(self):
        """ Configura o pipeline do GStreamer (playbin). """
        if self.playbin:
            self.playbin.set_state(Gst.State.NULL)

        self.playbin = Gst.ElementFactory.make("playbin", "playbin")
        if not self.playbin:
            print("ERRO: Elemento playbin não pôde ser criado.")
            sys.exit(1)

        # Conecta o vídeo ao widget da janela
        self.playbin.set_property("video-sink", Gst.ElementFactory.make("gtksink", "videosink"))
        
        bus = self.playbin.get_bus()
        bus.add_signal_watch()
        bus.connect("message::eos", self.on_eos) # Fim do vídeo
        bus.connect("message::error", self.on_error)

    def play_current_video(self):
        """ Inicia a reprodução do vídeo atual na playlist. """
        if 0 <= self.current_video_index < len(self.playlist):
            filepath = self.playlist[self.current_video_index]
            uri = "file://" + quote(filepath)
            self.player_window.set_title(os.path.basename(filepath))
            
            self.playbin.set_property("uri", uri)
            self.playbin.set_state(Gst.State.PLAYING)
            self.is_playing = True
            self.play_pause_button.set_icon_name("media-playback-pause-symbolic")

            if self.slider_update_handler:
                GLib.source_remove(self.slider_update_handler)
            self.slider_update_handler = GLib.timeout_add(500, self.update_slider)
            
            self.reset_hide_controls_timer()

    def on_eos(self, bus, msg):
        """ Chamado quando o vídeo atual termina (End Of Stream). """
        self.play_next()

    def play_next(self):
        """ Pula para o próximo vídeo na lista. """
        if self.is_shuffle:
            self.current_video_index = random.randint(0, len(self.playlist) - 1)
        else:
            self.current_video_index += 1
            if self.current_video_index >= len(self.playlist):
                self.current_video_index = 0 # Volta ao início
        
        self.play_current_video()

    def on_error(self, bus, msg):
        """ Trata erros do GStreamer. """
        err, debug = msg.parse_error()
        print(f"Erro no GStreamer: {err}, {debug}")
        self.play_next()

    def on_player_close(self, window, event):
        """ Chamado ao fechar a janela do player. """
        if self.playbin:
            self.playbin.set_state(Gst.State.NULL)
        if self.slider_update_handler:
            GLib.source_remove(self.slider_update_handler)
        if self.hide_controls_handler:
            GLib.source_remove(self.hide_controls_handler)
        self.player_window = None
        return False # Permite que a janela seja destruída

    def toggle_play_pause(self, widget):
        """ Alterna entre play e pause. """
        if self.is_playing:
            self.playbin.set_state(Gst.State.PAUSED)
            self.play_pause_button.set_icon_name("media-playback-start-symbolic")
        else:
            self.playbin.set_state(Gst.State.PLAYING)
            self.play_pause_button.set_icon_name("media-playback-pause-symbolic")
        self.is_playing = not self.is_playing
        self.reset_hide_controls_timer()

    def on_shuffle_toggled(self, widget):
        """ Alterna o modo aleatório. """
        self.is_shuffle = widget.get_active()

    def toggle_fullscreen(self, widget):
        """ Alterna o modo de tela cheia. """
        if self.is_fullscreen:
            self.player_window.unfullscreen()
            self.fullscreen_button.set_icon_name("view-fullscreen-symbolic")
        else:
            self.player_window.fullscreen()
            self.fullscreen_button.set_icon_name("view-restore-symbolic")
        self.is_fullscreen = not self.is_fullscreen

    def update_slider(self):
        """ Atualiza a posição do slider e o rótulo de tempo. """
        if not self.is_playing or self.playbin.get_state(0)[1] != Gst.State.PLAYING:
            return True

        success, duration = self.playbin.query_duration(Gst.Format.TIME)
        if success:
            self.slider.set_range(0, duration / Gst.SECOND)
            
            success, position = self.playbin.query_position(Gst.Format.TIME)
            if success:
                # Bloqueia o handler para evitar loop ao atualizar o valor
                self.slider.handler_block(self.slider_handler)
                self.slider.set_value(position / Gst.SECOND)
                self.slider.handler_unblock(self.slider_handler)

                # Atualiza o rótulo de tempo
                duration_str = self.format_time(duration)
                position_str = self.format_time(position)
                self.time_label.set_text(f"{position_str} / {duration_str}")

        return True # Mantém o timeout ativo

    def on_slider_seek(self, widget):
        """ Move a reprodução para a posição do slider. """
        seek_time = self.slider.get_value()
        self.playbin.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, seek_time * Gst.SECOND)
        self.reset_hide_controls_timer()

    def format_time(self, time_ns):
        """ Formata tempo em nanosegundos para HH:MM:SS ou MM:SS. """
        s = time_ns // 10**9
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        else:
            return f"{m:02d}:{s:02d}"

    def on_key_press(self, widget, event):
        """ Trata atalhos do teclado. """
        keyval_name = Gdk.keyval_name(event.keyval)
        if keyval_name == 'space':
            self.toggle_play_pause(None)
        elif keyval_name in ('f', 'F11'):
            self.toggle_fullscreen(None)
        elif keyval_name == 'Escape' and self.is_fullscreen:
            self.toggle_fullscreen(None)
        elif keyval_name == 'Right':
            self.seek_relative(10) # Avança 10s
        elif keyval_name == 'Left':
            self.seek_relative(-10) # Retrocede 10s

    def seek_relative(self, seconds):
        """ Avança ou retrocede no vídeo. """
        success, position = self.playbin.query_position(Gst.Format.TIME)
        if success:
            new_pos = position + (seconds * Gst.SECOND)
            if new_pos < 0:
                new_pos = 0
            self.playbin.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, new_pos)
        self.reset_hide_controls_timer()

    def on_mouse_motion(self, widget, event):
        """ Mostra os controles quando o mouse se move. """
        self.controls_box.show()
        self.player_window.get_window().set_cursor(None) # Cursor padrão
        self.reset_hide_controls_timer()
        
    def reset_hide_controls_timer(self):
        """ Reinicia o timer para esconder os controles. """
        if self.hide_controls_handler:
            GLib.source_remove(self.hide_controls_handler)
        self.hide_controls_handler = GLib.timeout_add(3000, self.hide_controls) # 3 segundos

    def hide_controls(self):
        """ Esconde os controles e o cursor do mouse. """
        if self.is_playing and self.player_window:
            self.controls_box.hide()
            # Esconde o cursor (cria um cursor em branco)
            pixmap = Gdk.Pixmap(None, 1, 1, 1)
            color = Gdk.Color(0, 0, 0)
            cursor = Gdk.Cursor(pixmap, pixmap, color, color, 0, 0)
            self.player_window.get_window().set_cursor(cursor)
        return False # Remove o timer

    def quit_app(self):
        """ Encerra a aplicação. """
        if self.playbin:
            self.playbin.set_state(Gst.State.NULL)
        Gtk.main_quit()

if __name__ == '__main__':
    app = VideoPlayerApp()
    app.run(sys.argv)
