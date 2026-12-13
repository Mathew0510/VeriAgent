import pathlib

p = pathlib.Path("sdk-python/veriagent_sdk.py")
txt = p.read_text(encoding="utf-8")
head = txt.split('if __name__ == "__main__":')[0].rstrip()

tail = '''

if __name__ == "__main__":
    if "--v3-self-test" in sys.argv:
        _run_v3_enterprise_self_test()
        sys.exit(0)
    if "--self-test" in sys.argv:
        _run_self_test()
'''

p.write_text(head + tail, encoding="utf-8", newline="\n")
print("Cleaned __main__ block in sdk-python/veriagent_sdk.py")
