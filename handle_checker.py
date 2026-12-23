"""Compatibility command-line checker. Run: py handle_checker.py NAME [NAME ...]"""
import sys
from ogtool_generators import clean_names
from ogtool_platforms import PLATFORMS, check
def main():
    names=clean_names(" ".join(sys.argv[1:]))[:20]
    if not names:
        print("Usage: py handle_checker.py NAME [NAME ...]")
        return
    print("For platform selection, accurate manual verification and saved results, run py finder.py.")
    # Report supported format and manual status only. API requests are paced.
    import time
    from ogtool_platforms import automatic
    paused=set()
    for name in names:
        for site in PLATFORMS:
            if site in paused:
                print(name,site,"uncertain","Platform paused.")
                continue
            status,note,pause=check(site,name)
            print(name,site,status,note)
            if pause: paused.add(site)
            if automatic(site): time.sleep(2)
if __name__=="__main__":
    main()
