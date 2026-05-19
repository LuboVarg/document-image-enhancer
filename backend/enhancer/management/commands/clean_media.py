from django.core.management.base import BaseCommand
from enhancer.services import cleanup_old_data

class Command(BaseCommand):
    help = 'Cleans up processed files and batches older than a specified number of hours.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours',
            type=int,
            default=24,
            help='Delete files older than this many hours (default: 24)',
        )

    def handle(self, *args, **options):
        hours = options['hours']
        self.stdout.write(f"Starting cleanup for files older than {hours} hours...")
        
        result = cleanup_old_data(hours_old=hours)
        
        self.stdout.write(self.style.SUCCESS(result))