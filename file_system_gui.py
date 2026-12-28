import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
from file_system_module import FileSystem, FileSystemError
print(json.dumps({"test": "success"}, indent=2))



class FileSystemFullGUI:
    def __init__(self, master):
        self.master = master
        self.master.title("Virtual File System")
        self.fs = FileSystem()

        self.setup_ui()

    def setup_ui(self):
        # Frame for displaying current directory and user
        self.info_frame = ttk.Frame(self.master, padding="10")
        self.info_frame.grid(row=0, column=0, columnspan=2, sticky="ew")

        self.current_dir_var = tk.StringVar()
        self.current_user_var = tk.StringVar()
        self.update_info()

        ttk.Label(self.info_frame, textvariable=self.current_dir_var).grid(row=0, column=0, sticky="w")
        ttk.Label(self.info_frame, textvariable=self.current_user_var).grid(row=1, column=0, sticky="w")

        # Treeview for file/directory list
        self.tree = ttk.Treeview(self.master, columns=('Type', 'Size', 'Owner'), selectmode='browse')
        self.tree.heading('#0', text='Name')
        self.tree.heading('Type', text='Type')
        self.tree.heading('Size', text='Size')
        self.tree.heading('Owner', text='Owner')
        self.tree.grid(row=1, column=0, columnspan=2, sticky="nsew")

        # Buttons for actions
        self.button_frame = ttk.Frame(self.master, padding="10")
        self.button_frame.grid(row=2, column=0, columnspan=2, sticky="ew")

        ttk.Button(self.button_frame, text="Create File", command=self.create_file).grid(row=0, column=0, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Create Directory", command=self.create_directory).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Delete", command=self.delete_item).grid(row=0, column=2, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Change Directory", command=self.change_directory).grid(row=0, column=3, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Change User", command=self.change_user).grid(row=0, column=4, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Get Info", command=self.get_info).grid(row=1, column=0, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Change Permissions", command=self.change_permissions).grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Read File", command=self.read_file).grid(row=1, column=2, padx=5, pady=5)
        ttk.Button(self.button_frame, text="Write to File", command=self.write_to_file).grid(row=1, column=3, padx=5, pady=5)

        # Configure resizing
        self.master.columnconfigure(0, weight=1)
        self.master.rowconfigure(1, weight=1)

        # Initialize file list
        self.update_file_list()

    def update_info(self):
        self.current_dir_var.set(f"Current Directory: {self.fs._get_current_path()}")
        self.current_user_var.set(f"Current User: {self.fs.current_user}")

    def update_file_list(self):
        self.tree.delete(*self.tree.get_children())
        contents = self.fs.list_directory()

        for name in contents['directories']:
            info = self.fs.get_file_info(name)
            self.tree.insert('', 'end', text=name, values=('Directory', info['size'], info['owner']))

        for name in contents['files']:
            info = self.fs.get_file_info(name)
            self.tree.insert('', 'end', text=name, values=('File', info['size'], info['owner']))

    def create_file(self):
        name = simpledialog.askstring("Create File", "Enter file name:")
        if name:
            content = simpledialog.askstring("Create File", "Enter file content:")
            try:
                self.fs.create_file(name, content or "")
                self.update_file_list()
            except FileSystemError as e:
                messagebox.showerror("Error", str(e))

    def create_directory(self):
        name = simpledialog.askstring("Create Directory", "Enter directory name:")
        if name:
            try:
                self.fs.create_directory(name)
                self.update_file_list()
            except FileSystemError as e:
                messagebox.showerror("Error", str(e))

    def delete_item(self):
        selected = self.tree.selection()
        if selected:
            name = self.tree.item(selected)['text']
            try:
                if self.tree.item(selected)['values'][0] == 'Directory':
                    self.fs.delete_directory(name)
                else:
                    self.fs.delete_file(name)
                self.update_file_list()
            except FileSystemError as e:
                messagebox.showerror("Error", str(e))

    def change_directory(self):
        path = simpledialog.askstring("Change Directory", "Enter directory path:")
        if path:
            try:
                self.fs.change_directory(path)
                self.update_info()
                self.update_file_list()
            except FileSystemError as e:
                messagebox.showerror("Error", str(e))

    def change_user(self):
        username = simpledialog.askstring("Change User", "Enter new username:")
        if username:
            self.fs.change_user(username)
            self.update_info()
            self.update_file_list()

    def get_info(self):
        selected = self.tree.selection()
        if selected:
            name = self.tree.item(selected)['text']
            try:
                info = self.fs.get_file_info(name)
                info_str = json.dumps(info, indent=2)
                messagebox.showinfo("File/Directory Info", info_str)
            except FileSystemError as e:
                messagebox.showerror("Error", str(e))

    def change_permissions(self):
        selected = self.tree.selection()
        if selected:
            name = self.tree.item(selected)['text']
            read = messagebox.askyesno("Change Permissions", f"Allow 'Read' permission for {name}?")
            write = messagebox.askyesno("Change Permissions", f"Allow 'Write' permission for {name}?")
            execute = messagebox.askyesno("Change Permissions", f"Allow 'Execute' permission for {name}?")
            try:
                self.fs.change_permissions(name, read, write, execute)
                messagebox.showinfo("Success", f"Permissions for '{name}' updated successfully.")
            except FileSystemError as e:
                messagebox.showerror("Error", str(e))

    def read_file(self):
        selected = self.tree.selection()
        if selected:
            name = self.tree.item(selected)['text']
            try:
                content = self.fs.read_file(name)
                messagebox.showinfo("Read File", f"Content of '{name}':\n{content}")
            except FileSystemError as e:
                messagebox.showerror("Error", str(e))

    def write_to_file(self):
        selected = self.tree.selection()
        if selected:
            name = self.tree.item(selected)['text']
            content = simpledialog.askstring("Write to File", f"Enter new content for '{name}':")
            if content:
                try:
                    self.fs.write_file(name, content)
                    messagebox.showinfo("Success", f"File '{name}' updated successfully.")
                except FileSystemError as e:
                    messagebox.showerror("Error", str(e))


def main():
    root = tk.Tk()
    FileSystemFullGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
