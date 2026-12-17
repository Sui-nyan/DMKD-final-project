"""CLI trace for the Relationship -> Reasoning -> Query pipeline."""
import argparse
import json
import sys

from .pipeline import analyze_question, answer_question


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run NL->Query pipeline and print the trace.')
    parser.add_argument('question')
    parser.add_argument('--locale', default='zh-TW', choices=['en', 'zh-TW'])
    parser.add_argument('--house', default='HOUSE-A', choices=['HOUSE-A', 'HOUSE-B'])
    parser.add_argument('--mode', default='showroom', choices=['showroom', 'formal'])
    parser.add_argument('--plan-only', action='store_true',
                        help='Stop after Relationship and Reasoning stages.')
    args = parser.parse_args(argv)
    try:
        runner = analyze_question if args.plan_only else answer_question
        result = runner(args.question, locale=args.locale, house=args.house, mode=args.mode)
    except (OSError, ValueError) as error:
        result = {'status': 'error', 'message': str(error)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get('status') not in {'error', 'processing_error', 'service_unavailable'} else 1


if __name__ == '__main__':
    sys.exit(main())
