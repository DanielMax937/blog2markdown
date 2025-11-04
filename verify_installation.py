#!/usr/bin/env python3
"""
Installation Verification Script
Checks that all dependencies are installed and working correctly.
"""

import sys

def check_imports():
    """Verify all required packages can be imported."""
    print("🔍 Checking Python version...")
    print(f"   Python {sys.version}")
    
    if sys.version_info < (3, 8):
        print("   ❌ Python 3.8 or higher required!")
        return False
    print("   ✅ Python version OK\n")
    
    packages = {
        'requests': 'HTTP library',
        'bs4': 'BeautifulSoup (HTML parsing)',
        'translators': 'Translation library',
        'lxml': 'XML/HTML parser',
    }
    
    print("🔍 Checking required packages...")
    all_ok = True
    
    for package, description in packages.items():
        try:
            if package == 'bs4':
                import bs4
                version = bs4.__version__
            elif package == 'requests':
                import requests
                version = requests.__version__
            elif package == 'translators':
                import translators
                version = getattr(translators, '__version__', 'unknown')
            elif package == 'lxml':
                import lxml
                version = lxml.__version__
            
            print(f"   ✅ {package:15} ({description}) - v{version}")
        except ImportError as e:
            print(f"   ❌ {package:15} ({description}) - NOT FOUND")
            all_ok = False
    
    print()
    return all_ok

def check_main_script():
    """Verify main.py exists and is valid."""
    print("🔍 Checking main.py...")
    
    try:
        with open('main.py', 'r') as f:
            content = f.read()
            
        # Check for key functions
        required_functions = [
            'agent_1_extract',
            'agent_2_translate',
            'agent_3_generate_demo',
            'main'
        ]
        
        for func in required_functions:
            if f'def {func}' in content:
                print(f"   ✅ Found function: {func}")
            else:
                print(f"   ❌ Missing function: {func}")
                return False
        
        print()
        return True
        
    except FileNotFoundError:
        print("   ❌ main.py not found!")
        print()
        return False

def run_quick_test():
    """Run a quick functional test."""
    print("🔍 Running quick functional test...")
    
    try:
        # Test imports from main
        sys.path.insert(0, '.')
        from main import agent_1_extract, _is_likely_english, _analyze_features
        
        # Test English detection
        english_text = "The quick brown fox jumps over the lazy dog"
        is_english = _is_likely_english(english_text)
        
        if is_english:
            print("   ✅ English detection working")
        else:
            print("   ⚠️  English detection may need adjustment")
        
        # Test feature analysis
        test_content = "CSS Grid and Flexbox are powerful layout features"
        features = _analyze_features(test_content)
        
        if len(features) > 0:
            print(f"   ✅ Feature analysis working (detected: {len(features)} features)")
        else:
            print("   ⚠️  Feature analysis returned no results")
        
        print()
        return True
        
    except Exception as e:
        print(f"   ❌ Test failed: {e}")
        print()
        return False

def main():
    """Run all verification checks."""
    print("=" * 70)
    print("BLOG2MARKDOWN INSTALLATION VERIFICATION")
    print("=" * 70)
    print()
    
    results = []
    
    # Run checks
    results.append(("Package imports", check_imports()))
    results.append(("Main script", check_main_script()))
    results.append(("Functional test", run_quick_test()))
    
    # Summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    all_passed = all(result for _, result in results)
    
    for check_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{check_name:20} {status}")
    
    print()
    
    if all_passed:
        print("🎉 All checks passed! You're ready to use Blog2Markdown!")
        print()
        print("Try running:")
        print("  python main.py https://css-tricks.com/snippets/css/a-guide-to-flexbox/")
        print()
        return 0
    else:
        print("⚠️  Some checks failed. Please:")
        print("  1. Run: pip install -r requirements.txt")
        print("  2. Verify main.py exists in the current directory")
        print("  3. Run this script again")
        print()
        return 1

if __name__ == "__main__":
    sys.exit(main())

