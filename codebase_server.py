# codebase_server.py
from mcp.server.fastmcp import FastMCP
import os
from pathlib import Path
import subprocess

mcp = FastMCP("CodebaseEditor")

# Set your codebase root directory
CODEBASE_ROOT = "/home/wesleey/Documents/Partyjor/PartyJor-Mobile-FrontEnd" 

def safe_path(filepath: str) -> Path:
    """Ensure path is within codebase root for security"""
    full_path = Path(CODEBASE_ROOT) / filepath
    resolved = full_path.resolve()
    root = Path(CODEBASE_ROOT).resolve()
    
    if not str(resolved).startswith(str(root)):
        raise ValueError(f"Access denied: {filepath} is outside codebase")
    
    return resolved

@mcp.tool()
def read_file(filepath: str) -> str:
    """
    Read the contents of a file from the codebase.
    
    Args:
        filepath: Relative path to the file (e.g., 'src/main.py')
    """
    try:
        path = safe_path(filepath)
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"

@mcp.tool()
def write_file(filepath: str, content: str) -> str:
    """
    Write content to a file in the codebase. Creates file if it doesn't exist.
    
    Args:
        filepath: Relative path to the file (e.g., 'src/new_file.py')
        content: Content to write to the file
    """
    try:
        path = safe_path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return f"Successfully wrote to {filepath}"
    except Exception as e:
        return f"Error writing file: {str(e)}"

@mcp.tool()
def list_files(directory: str = ".") -> str:
    """
    List files and directories in the specified directory.
    
    Args:
        directory: Relative path to directory (e.g., 'src')
    """
    try:
        path = safe_path(directory)
        
        if not path.is_dir():
            return f"Error: {directory} is not a directory"
        
        items = []
        for item in sorted(path.iterdir()):
            rel_path = item.relative_to(Path(CODEBASE_ROOT))
            item_type = "📁" if item.is_dir() else "📄"
            items.append(f"{item_type} {rel_path}")
        
        return "\n".join(items) if items else "Directory is empty"
    except Exception as e:
        return f"Error listing directory: {str(e)}"

@mcp.tool()
def search_in_files(pattern: str, directory: str = ".", extension: str = ".py") -> str:
    """
    Search for a pattern in files within a directory.
    
    Args:
        pattern: Text pattern to search for
        directory: Relative directory path to search in
        extension: File extension to filter by (e.g., '.py', '.js')
    """
    try:
        path = safe_path(directory)
        results = []
        
        for file_path in path.rglob(f"*{extension}"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if pattern in content:
                        rel_path = file_path.relative_to(Path(CODEBASE_ROOT))
                        # Find line numbers
                        lines = content.split('\n')
                        matches = [i+1 for i, line in enumerate(lines) if pattern in line]
                        results.append(f"{rel_path} (lines: {', '.join(map(str, matches))})")
            except:
                continue
        
        if results:
            return "Found in:\n" + "\n".join(results)
        return f"No matches found for '{pattern}'"
    except Exception as e:
        return f"Error searching: {str(e)}"

@mcp.tool()
def replace_in_file(filepath: str, old_text: str, new_text: str) -> str:
    """
    Replace text in a file.
    
    Args:
        filepath: Relative path to the file
        old_text: Text to replace
        new_text: Replacement text
    """
    try:
        path = safe_path(filepath)
        
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if old_text not in content:
            return f"Text '{old_text}' not found in {filepath}"
        
        new_content = content.replace(old_text, new_text)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        return f"Successfully replaced text in {filepath}"
    except Exception as e:
        return f"Error replacing text: {str(e)}"

@mcp.tool()
def append_to_file(filepath: str, content: str) -> str:
    """
    Append content to the end of a file.
    
    Args:
        filepath: Relative path to the file
        content: Content to append
    """
    try:
        path = safe_path(filepath)
        
        with open(path, 'a', encoding='utf-8') as f:
            f.write(content)
        
        return f"Successfully appended to {filepath}"
    except Exception as e:
        return f"Error appending to file: {str(e)}"

@mcp.tool()
def batch_write_files(files: list) -> str:
    """
    Write multiple files at once. This is more efficient than calling write_file multiple times.
    Use this when you need to create or update several files as part of an implementation.
    
    Args:
        files: A list of dictionaries, each with 'filepath' and 'content' keys.
               Example: [{"filepath": "src/utils.ts", "content": "export const foo = 1;"}, 
                         {"filepath": "src/types.ts", "content": "export type Bar = string;"}]
    """
    try:
        results = []
        success_count = 0
        error_count = 0
        
        for file_info in files:
            filepath = file_info.get('filepath', '')
            content = file_info.get('content', '')
            
            if not filepath:
                results.append(f"❌ Missing filepath in entry")
                error_count += 1
                continue
                
            try:
                path = safe_path(filepath)
                path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                results.append(f"✅ {filepath}")
                success_count += 1
            except Exception as e:
                results.append(f"❌ {filepath}: {str(e)}")
                error_count += 1
        
        summary = f"\n📊 Batch write complete: {success_count} succeeded, {error_count} failed\n"
        return summary + "\n".join(results)
    except Exception as e:
        return f"Error in batch write: {str(e)}"

@mcp.tool()
def check_errors(filepath: str = None) -> str:
    """
    Check for syntax and type errors using tsc and eslint.
    
    Args:
        filepath: Optional relative path to a specific file to check. 
                  If omitted, checks the entire project.
    """
    try:
        # Ensure we are working in the codebase root
        cwd = Path(CODEBASE_ROOT).resolve()
        
        results = []
        
        # 1. Run TypeScript Compiler (Type checking)
        # We run tsc --noEmit to check for type errors without generating files
        tsc_cmd = ["npx", "tsc", "--noEmit", "--pretty", "false"]
        
        try:
            # We run tsc on the whole project because tsc works best with full context
            process = subprocess.run(tsc_cmd, cwd=cwd, capture_output=True, text=True)
            
            if process.returncode == 0:
                results.append("✅ TypeScript check passed.")
            else:
                output = process.stdout
                if filepath:
                    # Filter for errors related to the specific file
                    # tsc output format usually includes the filename
                    filtered_lines = [line for line in output.split('\n') if filepath in line]
                    if filtered_lines:
                        results.append(f"❌ TypeScript errors in {filepath}:\n" + "\n".join(filtered_lines))
                    else:
                        results.append(f"✅ No TypeScript errors found in {filepath} (checked against full project).")
                else:
                    # Limit output size if it's too huge
                    if len(output) > 5000:
                        output = output[:5000] + "\n... (output truncated)"
                    results.append("❌ TypeScript errors:\n" + output)
        except Exception as e:
             results.append(f"⚠️ Could not run 'tsc': {str(e)}")

        # 2. Run ESLint
        eslint_cmd = ["npx", "eslint", "--no-color"]
        if filepath:
            eslint_cmd.append(filepath)
        else:
            eslint_cmd.append(".")
            
        try:
            process = subprocess.run(eslint_cmd, cwd=cwd, capture_output=True, text=True)
            if process.returncode == 0:
                results.append("✅ ESLint passed.")
            else:
                results.append("❌ ESLint errors:\n" + process.stdout)
        except Exception as e:
             results.append(f"⚠️ Could not run 'eslint': {str(e)}")

        return "\n\n".join(results)

    except Exception as e:
        return f"Error checking errors: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport="stdio")