from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
import random
from django.contrib.auth.hashers import make_password


class Command(BaseCommand):
    help = 'Заполняет базу данных пользователями и связанными данными'
    
    def __init__(self):
        super().__init__()
        self.fake = Faker('ru_RU')
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--users',
            type=int,
            default=50,
            help='Количество пользователей для создания'
        )
        parser.add_argument(
            '--profiles',
            action='store_true',
            help='Создать профили для пользователей'
        )
        parser.add_argument(
            '--subscriptions',
            action='store_true',
            help='Создать подписки между пользователями'
        )
        parser.add_argument(
            '--groups',
            action='store_true',
            help='Создать музыкальные группы'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Создать всё (пользователи, профили, подписки, группы)'
        )
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Очистить существующие данные перед заполнением'
        )
    
    def handle(self, *args, **options):
        if options['flush']:
            self.flush_data()
        
        users_count = options['users']
        
        try:
            with transaction.atomic():
                users = self.create_users(users_count)
                
                if options['all'] or options['profiles']:
                    self.create_profiles(users)
                
                if options['all'] or options['groups']:
                    self.create_groups(users)
                
                if options['all'] or options['subscriptions']:
                    self.create_subscriptions(users)
                
            self.stdout.write(
                self.style.SUCCESS(f'Успешно создано данных для {len(users)} пользователей')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка: {str(e)}')
            )
            raise
    
    def flush_data(self):
        from apps.users.models import CustomUser, UserProfile, UserSubscription, Band, Comment
        
        self.stdout.write('Очищаю существующие данные...')
        
        Comment.objects.all().delete()
        UserSubscription.objects.all().delete()
        Band.objects.all().delete()
        UserProfile.objects.all().delete()
        CustomUser.objects.all().delete()
        
        self.stdout.write('Данные очищены')
    
    def create_users(self, count):
        from apps.users.models import CustomUser
        
        self.stdout.write(f'Создаю {count} пользователей...')
        
        users = []
        used_usernames = set()
        used_emails = set()
        
        for i in range(count):
            while True:
                username = self.fake.user_name()
                if username not in used_usernames:
                    used_usernames.add(username)
                    break
            
            while True:
                email = self.fake.email()
                if email not in used_emails:
                    used_emails.add(email)
                    break
            
            user = CustomUser(
                username=username,
                email=email,
                first_name=self.fake.first_name(),
                last_name=self.fake.last_name(),
                phone=self.fake.phone_number()[:20],
                birth_date=self.fake.date_of_birth(minimum_age=16, maximum_age=80),
                is_artist=self.fake.boolean(chance_of_getting_true=25),
                is_verified=self.fake.boolean(chance_of_getting_true=15),
                password=make_password('password123')
            )
            
            if self.fake.boolean(chance_of_getting_true=30):
                user.avatar = f'avatars/fake_avatar_{random.randint(1, 10)}.jpg'
            
            users.append(user)
            
            if (i + 1) % 10 == 0:
                self.stdout.write(f'Подготовлено {i + 1}/{count} пользователей')
        
        created_users = CustomUser.objects.bulk_create(users)
        return CustomUser.objects.all().order_by('-id')[:count]
    
    def create_profiles(self, users):
        from apps.users.models import UserProfile
        
        self.stdout.write('Создаю профили пользователей...')
        
        profiles = []
        for user in users:
            profile = UserProfile(
                user=user,
                bio=self.fake.text(max_nb_chars=200) if self.fake.boolean(chance_of_getting_true=70) else None,
                location=self.fake.city() if self.fake.boolean(chance_of_getting_true=60) else None,
                website=self.fake.url() if user.is_artist and self.fake.boolean(chance_of_getting_true=40) else None,
                about=self.fake.paragraph() if self.fake.boolean(chance_of_getting_true=50) else None,
                auditioned_time=random.randint(0, 100000)
            )
            profiles.append(profile)
        
        UserProfile.objects.bulk_create(profiles)
        self.stdout.write(f'Создано {len(profiles)} профилей')
    
    def create_groups(self, users):
        from apps.users.models import Band
        
        artists = [user for user in users if user.is_artist]
        if not artists:
            self.stdout.write('Нет артистов для создания групп')
            return
        
        groups_count = min(len(artists) // 3, 10)
        self.stdout.write(f'Создаем {groups_count} музыкальных групп')
        
        groups = []
        for i in range(groups_count):
            owner = random.choice(artists)
            group = Band(
                name=f"{self.fake.word().title()} {random.choice(['Band', 'Group', 'Collective', 'Ensemble'])}",
                owner=owner
            )
            groups.append(group)
        
        created_groups = Band.objects.bulk_create(groups)
        
        for group in Band.objects.filter(id__in=[g.id for g in created_groups]):
            members_count = random.randint(2, min(5, len(artists)))
            members = random.sample(artists, members_count)
            group.members.set(members)
        
        self.stdout.write(f'Создано {len(created_groups)} групп')
    
    def create_subscriptions(self, users):
        from apps.users.models import UserSubscription
        
        self.stdout.write('Создем подписки между пользователями')
        
        subscriptions = []
        created_pairs = set()
        
        for user in users:
            subscription_count = random.randint(0, min(10, len(users) - 1))
            
            potential_targets = [u for u in users if u != user]
            targets = random.sample(potential_targets, subscription_count)
            
            for target in targets:
                pair = (user.id, target.id)
                if pair not in created_pairs:
                    created_pairs.add(pair)
                    subscriptions.append(
                        UserSubscription(
                            subscriber=user,
                            target_user=target
                        )
                    )
        
        UserSubscription.objects.bulk_create(subscriptions)
        self.stdout.write(f'Создано {len(subscriptions)} подписок')
    
    def create_comments(self, users):
        from apps.users.models import Comment
        
        self.stdout.write('Создаем комментарии')
        
        comments = []
        for i in range(random.randint(50, 200)):
            comment = Comment(
                user=random.choice(users),
                content=self.fake.paragraph(),
                pinned=self.fake.boolean(chance_of_getting_true=5)
            )
            comments.append(comment)
        
        Comment.objects.bulk_create(comments)
        self.stdout.write(f'Создано {len(comments)} комментариев')