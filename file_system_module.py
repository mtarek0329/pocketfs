import time
import json
import os
import pickle
from typing import List, Dict, Union, Optional

class FileSystemError(Exception):
    """Base class for file system errors."""
    pass

class PermissionError(FileSystemError):
    """Raised when a user doesn't have permission to perform an action."""
    pass

class FileNotFoundError(FileSystemError):   
    """Raised when a file or directory is not found."""
    pass

class FileExistsError(FileSystemError):
    """Raised when trying to create a file or directory that already exists."""
    pass

class NotADirectoryError(FileSystemError):
    """Raised when trying to perform directory operations on a file."""
    pass

class InvalidNameError(FileSystemError):
    """Raised when trying to create a file or directory with an invalid name."""
    pass

class DiskFullError(FileSystemError):
    """Raised when the disk is full and no more blocks can be allocated."""
    pass

class Permission:
    """Represents file or directory permissions."""

    def __init__(self, owner: str, read: bool = True, write: bool = True, execute: bool = False):
        self.owner = owner
        self.read = read
        self.write = write
        self.execute = execute

class Inode:
    """Represents file or directory metadata."""

    def __init__(self, file_type: str, size: int = 0, owner: str = "root"):
        self.file_type = file_type
        self.size = size
        self.created_at = time.time()
        self.modified_at = time.time()
        self.block_pointers: List[int] = []
        self.permissions = Permission(owner)

class Block:
    """Represents a block of data on the virtual disk."""

    def __init__(self, data: str = ""):
        self.data = data

class VirtualDisk:
    """Simulates a disk with blocks of data."""

    def __init__(self, total_blocks: int = 1000, block_size: int = 1024):
        self.total_blocks = total_blocks
        self.block_size = block_size
        self.blocks: List[Block] = [Block() for _ in range(total_blocks)]
        self.free_blocks: List[int] = list(range(total_blocks))

    def allocate_block(self) -> int:
        """Allocates a free block and returns its number."""
        if not self.free_blocks:
            self.expand_disk()
        return self.free_blocks.pop(0)

    def free_block(self, block_number: int):
        """Frees a block, making it available for future allocation."""
        self.blocks[block_number] = Block()
        self.free_blocks.append(block_number)

    def write_to_block(self, block_number: int, data: str):
        """Writes data to a specific block."""
        self.blocks[block_number].data = data[:self.block_size]

    def read_from_block(self, block_number: int) -> str:
        """Reads data from a specific block."""
        return self.blocks[block_number].data

    def expand_disk(self):
        """Expands the disk by 10% when it's full."""
        new_blocks = self.total_blocks // 10
        self.blocks.extend([Block() for _ in range(new_blocks)])
        self.free_blocks.extend(range(self.total_blocks, self.total_blocks + new_blocks))
        self.total_blocks += new_blocks
        print(f"Disk expanded. New total blocks: {self.total_blocks}")

class File:
    """Represents a file in the file system."""

    def __init__(self, name: str, inode: Inode):
        self.name = name
        self.inode = inode

class Directory:
    """Represents a directory in the file system."""

    def __init__(self, name: str, inode: Inode, parent: Optional['Directory'] = None):
        self.name = name
        self.inode = inode
        self.parent = parent
        self.contents: Dict[str, Union[File, 'Directory']] = {}

class FileSystem:
    """Manages the file system operations."""

    def __init__(self, disk_size: int = 1000000):
        self.virtual_disk = VirtualDisk(disk_size // 1024)
        self.root = Directory("/", Inode("directory"))
        self.current_directory = self.root
        self.current_user = "root"

    def create_file(self, name: str, content: str = ""):
        """Creates a new file with the given name and content."""
        self._validate_name(name)
        if name in self.current_directory.contents:
            raise FileExistsError(f"File '{name}' already exists in {self._get_current_path()}")

        inode = Inode("file", len(content), self.current_user)
        new_file = File(name, inode)

        try:
            self._write_content(new_file, content)
        except DiskFullError:
            raise DiskFullError(f"Cannot create file '{name}': Disk is full")

        self.current_directory.contents[name] = new_file

    def delete_file(self, name: str):
        """Deletes the file with the given name."""
        if name not in self.current_directory.contents:
            raise FileNotFoundError(f"File '{name}' not found in {self._get_current_path()}")

        file = self.current_directory.contents[name]
        if isinstance(file, Directory):
            raise NotADirectoryError(f"'{name}' is a directory, not a file")

        if not self._check_permission(file.inode, "write"):
            raise PermissionError(f"You don't have permission to delete '{name}'")

        for block_number in file.inode.block_pointers:
            self.virtual_disk.free_block(block_number)

        del self.current_directory.contents[name]

    def read_file(self, name: str) -> str:
        """Reads and returns the content of the file with the given name."""
        if name not in self.current_directory.contents:
            raise FileNotFoundError(f"File '{name}' not found in {self._get_current_path()}")

        file = self.current_directory.contents[name]
        if isinstance(file, Directory):
            raise NotADirectoryError(f"'{name}' is a directory, not a file")

        if not self._check_permission(file.inode, "read"):
            raise PermissionError(f"You don't have permission to read '{name}'")

        return ''.join(self.virtual_disk.read_from_block(block_number)
                       for block_number in file.inode.block_pointers)

    def write_file(self, name: str, content: str):
        """Writes the given content to the file with the given name."""
        if name not in self.current_directory.contents:
            raise FileNotFoundError(f"File '{name}' not found in {self._get_current_path()}")

        file = self.current_directory.contents[name]
        if isinstance(file, Directory):
            raise NotADirectoryError(f"'{name}' is a directory, not a file")

        if not self._check_permission(file.inode, "write"):
            raise PermissionError(f"You don't have permission to write to '{name}'")

        for block_number in file.inode.block_pointers:
            self.virtual_disk.free_block(block_number)

        try:
            self._write_content(file, content)
        except DiskFullError:
            raise DiskFullError(f"Cannot write to file '{name}': Disk is full")

    def create_directory(self, name: str):
        """Creates a new directory with the given name."""
        self._validate_name(name)
        if name in self.current_directory.contents:
            raise FileExistsError(f"Directory '{name}' already exists in {self._get_current_path()}")

        new_directory = Directory(name, Inode("directory", owner=self.current_user), self.current_directory)
        self.current_directory.contents[name] = new_directory

    def change_directory(self, path: str):
        """Changes the current directory to the one specified by the path."""
        if path == "/":
            self.current_directory = self.root
            return

        parts = path.split("/")
        current = self.root if path.startswith("/") else self.current_directory

        for part in parts:
            if part == "":
                continue
            elif part == "..":
                if current.parent:
                    current = current.parent
            elif part in current.contents:
                next_dir = current.contents[part]
                if isinstance(next_dir, Directory):
                    if not self._check_permission(next_dir.inode, "execute"):
                        raise PermissionError(f"You don't have permission to access '{part}'")
                    current = next_dir
                else:
                    raise NotADirectoryError(f"'{part}' is not a directory")
            else:
                raise NotADirectoryError(f"Directory '{part}' not found in {self._get_current_path()}")

        self.current_directory = current

    def list_directory(self) -> Dict[str, List[str]]:
        """Lists the contents of the current directory."""
        files = []
        directories = []
        for name, item in self.current_directory.contents.items():
            if isinstance(item, File):
                files.append(name)
            elif isinstance(item, Directory):
                directories.append(name)
        return {"files": files, "directories": directories}

    def get_file_info(self, name: str) -> Dict[str, Union[str, int, float, Dict[str, bool]]]:
        """Returns information about the file or directory with the given name."""
        if name not in self.current_directory.contents:
            raise FileNotFoundError(f"File or directory '{name}' not found in {self._get_current_path()}")

        item = self.current_directory.contents[name]
        return {
            "name": item.name,
            "type": item.inode.file_type,
            "size": item.inode.size,
            "created_at": item.inode.created_at,
            "modified_at": item.inode.modified_at,
            "block_count": len(item.inode.block_pointers),
            "owner": item.inode.permissions.owner,
            "permissions": {
                "read": item.inode.permissions.read,
                "write": item.inode.permissions.write,
                "execute": item.inode.permissions.execute
            }
        }

    def _check_permission(self, inode: Inode, permission: str) -> bool:
        """Checks if the current user has the specified permission for the given inode."""
        if self.current_user == "root":
            return True
        if self.current_user == inode.permissions.owner:
            return getattr(inode.permissions, permission)
        return False

    def change_permissions(self, name: str, read: bool, write: bool, execute: bool):
        """Changes the permissions of the file or directory with the given name."""
        if name not in self.current_directory.contents:
            raise FileNotFoundError(f"File or directory '{name}' not found in {self._get_current_path()}")

        item = self.current_directory.contents[name]
        if self.current_user != "root" and self.current_user != item.inode.permissions.owner:
            raise PermissionError(f"You don't have permission to change permissions of '{name}'")

        item.inode.permissions.read = read
        item.inode.permissions.write = write
        item.inode.permissions.execute = execute

    def change_user(self, username: str):
        """Changes the current user."""
        self.current_user = username

    def _write_content(self, file: File, content: str):
        """Writes content to the given file, allocating blocks as needed."""
        chunk_size = self.virtual_disk.block_size
        chunks = [content[i:i+chunk_size] for i in range(0, len(content), chunk_size)]

        try:
            file.inode.block_pointers = [self.virtual_disk.allocate_block() for _ in chunks]
        except IndexError:
            raise DiskFullError("Disk is full")

        for block_number, chunk in zip(file.inode.block_pointers, chunks):
            self.virtual_disk.write_to_block(block_number, chunk)

        file.inode.size = len(content)
        file.inode.modified_at = time.time()

    def delete_directory(self, name: str):
        """Deletes the directory with the given name and all its contents."""
        if name not in self.current_directory.contents:
            raise FileNotFoundError(f"Directory '{name}' not found in {self._get_current_path()}")

        directory = self.current_directory.contents[name]
        if not isinstance(directory, Directory):
            raise NotADirectoryError(f"'{name}' is not a directory")

        if not self._check_permission(directory.inode, "write"):
            raise PermissionError(f"You don't have permission to delete '{name}'")

        self._recursive_delete(directory)
        del self.current_directory.contents[name]

    def _recursive_delete(self, directory: Directory):
        """Recursively deletes all contents of the given directory."""
        for name, item in list(directory.contents.items()):
            if isinstance(item, File):
                for block_number in item.inode.block_pointers:
                    self.virtual_disk.free_block(block_number)
            elif isinstance(item, Directory):
                self._recursive_delete(item)
            del directory.contents[name]

    def _validate_name(self, name: str):
        """Validates that the given name is allowed for files and directories."""
        if not name or name[0] == '.' or '/' in name or '\0' in name:
            raise InvalidNameError(f"Invalid name: '{name}'")

    def _get_current_path(self) -> str:
        """Returns the current directory path."""
        path = []
        current = self.current_directory
        while current != self.root:
            path.insert(0, current.name)
            current = current.parent
        return '/' + '/'.join(path)

    def save_state(self, filename: str):
        """Saves the current state of the file system to a file."""
        with open(filename, 'wb') as f:
            pickle.dump((self.virtual_disk, self.root, self.current_directory, self.current_user), f)

    def load_state(self, filename: str):
        """Loads the state of the file system from a file."""
        with open(filename, 'rb') as f:
            self.virtual_disk, self.root, self.current_directory, self.current_user = pickle.load(f)

def print_menu():
    """Prints the main menu options."""
    print("\n--- File System Menu ---")
    print("1. Create File")
    print("2. Read File")
    print("3. Write toFile")
    print("4. Delete File")
    print("5. Create Directory")
    print("6. Change Directory")
    print("7. List Directory Contents")
    print("8. Get File/Directory Info")
    print("9. Change Permissions")
    print("10. Change User")
    print("11. Delete Directory")
    print("12. Save File System State")
    print("13. Load File System State")
    print("14. Exit")

def main():
    """Main function to run the file system simulation."""
    fs = FileSystem()
    
    while True:
        print(f"\nCurrent Directory: {fs._get_current_path()}")
        print(f"Current User: {fs.current_user}")
        print_menu()
        choice = input("Enter your choice (1-14): ")
        
        try:
            if choice == '1':
                name = input("Enter file name: ")
                content = input("Enter file content: ")
                fs.create_file(name, content)
                print(f"File '{name}' created successfully.")
            
            elif choice == '2':
                name = input("Enter file name to read: ")
                content = fs.read_file(name)
                print(f"Content of '{name}':\n{content}")
            
            elif choice == '3':
                name = input("Enter file name to write: ")
                content = input("Enter new content: ")
                fs.write_file(name, content)
                print(f"File '{name}' updated successfully.")
            
            elif choice == '4':
                name = input("Enter file name to delete: ")
                fs.delete_file(name)
                print(f"File '{name}' deleted successfully.")
            
            elif choice == '5':
                name = input("Enter directory name: ")
                fs.create_directory(name)
                print(f"Directory '{name}' created successfully.")
            
            elif choice == '6':
                path = input("Enter directory path (use '..' to go up, '/' for root): ")
                fs.change_directory(path)
                print(f"Changed to directory: {fs._get_current_path()}")
            
            elif choice == '7':
                contents = fs.list_directory()
                print("Directory contents:")
                print("Files:", ", ".join(contents['files']))
                print("Directories:", ", ".join(contents['directories']))
            
            elif choice == '8':
                name = input("Enter file or directory name: ")
                info = fs.get_file_info(name)
                print(json.dumps(info, indent=2, default=str))
            
            elif choice == '9':
                name = input("Enter file or directory name: ")
                read = input("Read permission (y/n): ").lower() == 'y'
                write = input("Write permission (y/n): ").lower() == 'y'
                execute = input("Execute permission (y/n): ").lower() == 'y'
                fs.change_permissions(name, read, write, execute)
                print(f"Permissions for '{name}' updated successfully.")
            
            elif choice == '10':
                username = input("Enter new username: ")
                fs.change_user(username)
                print(f"Changed user to: {username}")
            
            elif choice == '11':
                name = input("Enter directory name to delete: ")
                fs.delete_directory(name)
                print(f"Directory '{name}' deleted successfully.")
            
            elif choice == '12':
                filename = input("Enter filename to save state: ")
                fs.save_state(filename)
                print(f"File system state saved to '{filename}'.")
            
            elif choice == '13':
                filename = input("Enter filename to load state: ")
                fs.load_state(filename)
                print(f"File system state loaded from '{filename}'.")
            
            elif choice == '14':
                print("Exiting the file system. Goodbye!")
                break
            
            else:
                print("Invalid choice. Please enter a number between 1 and 14.")
        
        except FileSystemError as e:
            print(f"Error: {str(e)}")

if __name__ == "__main__":
    main()
