"""CLI trace for the Relationship -> Reasoning stages."""
import argparse
import json
import sys

from .pipeline import analyze_question


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run NL->Query stages 1-2 and print the trace.')
    parser.add_argument('question')
    parser.add_argument('--locale', default='zh-TW', choices=['en', 'zh-TW'])
    parser.add_argument('--house', default='HOUSE-A', choices=['HOUSE-A', 'HOUSE-B'])
    parser.add_argument('--mode', default='showroom', choices=['showroom', 'formal'])
    args = parser.parse_args(argv)
    try:
        result = analyze_question(
            args.question, locale=args.locale, house=args.house, mode=args.mode)
    except (OSError, ValueError) as error:
        result = {'status': 'error', 'message': str(error)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get('status') != 'error' else 1


if __name__ == '__main__':
    sys.exit(main())
