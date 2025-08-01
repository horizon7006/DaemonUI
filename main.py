import gi
import subprocess

gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GObject

class DaemonUIWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="DaemonUI - SystemD Service Manager")
        self.set_default_size(600, 400)

        # Main layout
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.add(vbox)

        # Refresh button
        refresh_btn = Gtk.Button(label="Refresh Services")
        refresh_btn.connect("clicked", self.on_refresh_clicked)
        vbox.pack_start(refresh_btn, False, False, 0)

        # TreeView for services
        self.store = Gtk.ListStore(str, str, str)  # Service, Loaded, Active
        self.treeview = Gtk.TreeView(model=self.store)
        self.treeview.connect("button-press-event", self.on_button_press_event)

        for i, col_title in enumerate(["Service", "Loaded", "Active"]):
            renderer = Gtk.CellRendererText()
            column = Gtk.TreeViewColumn(col_title, renderer, text=i)
            self.treeview.append_column(column)

        scrolled = Gtk.ScrolledWindow()
        scrolled.add(self.treeview)
        vbox.pack_start(scrolled, True, True, 0)

        # Context menu
        self.menu = Gtk.Menu()
        self.start_item = Gtk.MenuItem(label="Start")
        self.stop_item = Gtk.MenuItem(label="Stop")
        self.restart_item = Gtk.MenuItem(label="Restart")
        for item in (self.start_item, self.stop_item, self.restart_item):
            item.connect("activate", self.on_menu_item_activate)
            self.menu.append(item)
        self.menu.show_all()

        # Initial load
        self.load_services()

    def on_refresh_clicked(self, button):
        self.load_services()

    def load_services(self):
        self.store.clear()
        try:
            output = subprocess.check_output([
                'systemctl', 'list-units', '--type=service', '--all', '--no-pager', '--no-legend'
            ], text=True)
            for line in output.splitlines():
                parts = line.split()
                if len(parts) >= 5:
                    service = parts[0]
                    loaded = parts[2]
                    active = parts[3]
                    self.store.append([service, loaded, active])
        except subprocess.CalledProcessError as e:
            print(f"Error loading services: {e}")

    def on_button_press_event(self, treeview, event):
        if event.button == 3:  # Right-click
            x = int(event.x)
            y = int(event.y)
            pth_info = treeview.get_path_at_pos(x, y)
            if pth_info is not None:
                path, col, cell_x, cell_y = pth_info
                treeview.grab_focus()
                treeview.set_cursor(path, col, 0)
                model, iter_ = treeview.get_selection().get_selected()
                self.selected_service = model.get_value(iter_, 0)
                status = model.get_value(iter_, 2)
                # enable/disable menu items based on status
                self.start_item.set_sensitive(status != 'active')
                self.stop_item.set_sensitive(status == 'active')
                self.restart_item.set_sensitive(status == 'active')
                self.menu.popup_at_pointer(event)
            return True
        return False

    def on_menu_item_activate(self, menuitem):
        cmd_map = {
            self.start_item: 'start',
            self.stop_item: 'stop',
            self.restart_item: 'restart'
        }
        action = cmd_map.get(menuitem)
        if action and self.selected_service:
            try:
                subprocess.check_call(['sudo', 'systemctl', action, self.selected_service])
                self.load_services()
            except subprocess.CalledProcessError as e:
                dialog = Gtk.MessageDialog(
                    transient_for=self,
                    flags=0,
                    message_type=Gtk.MessageType.ERROR,
                    buttons=Gtk.ButtonsType.OK,
                    text=f"Failed to {action} {self.selected_service}",
                )
                dialog.format_secondary_text(str(e))
                dialog.run()
                dialog.destroy()

if __name__ == "__main__":
    win = DaemonUIWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()

