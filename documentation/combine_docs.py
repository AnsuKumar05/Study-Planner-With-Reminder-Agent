"""
Combine all documentation files into a single Total.md file.
"""
import os
from pathlib import Path


def combine_docs():
    """Combine numbered markdown files into Total.md."""
    current_dir = Path(__file__).parent
    
    # Files in order
    files = [
        "0_Synopsis.md",
        "1_Introduction.md",
        "2_Modules_Description.md",
        "3_System_Specification.md",
        "4_Software_Description.md",
        "5_System_Analysis.md",
        "6_System_Design.md",
        "7_Testing_and_Implementation.md",
        "8_Conclusion.md",
        "9_Data_Flow_Diagram.md",
        "10_Table_Structure.md",
        "11_Source_Code.md",
        "12_Screenshots.md",
        "13_Bibliography.md",
    ]
    
    combined_content = []
    
    for filename in files:
        filepath = current_dir / filename
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
                combined_content.append(content)
                print(f"Added: {filename}")
        else:
            print(f"Warning: {filename} not found")
    
    # Write combined file
    output_path = current_dir / "Total.md"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n\n---\n\n".join(combined_content))
    
    # Calculate stats
    total_chars = len("\n\n---\n\n".join(combined_content))
    print(f"\nTotal.md created: {total_chars:,} characters")
    print("Done!")


if __name__ == "__main__":
    combine_docs()
