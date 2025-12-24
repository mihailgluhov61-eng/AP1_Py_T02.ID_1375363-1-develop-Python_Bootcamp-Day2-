
import asyncio  
import aiohttp 
import aiofiles 
import os  
from pathlib import Path 
from urllib.parse import urlparse  
import sys 


class ImageDownloader:
    
    def __init__(self):
        self.download_results = [] 
        self.download_path = ""  

    async def download_image(self, session, url, filename):
        try:

            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:  
                    filepath = os.path.join(self.download_path, filename)
                    async with aiofiles.open(filepath, 'wb') as f:
                        await f.write(await response.read())
                    return "Успех", url, filename
                else:
                    return "Ошибка", url, f"HTTP статус: {response.status}"
        except Exception as e:
            return "Ошибка", url, f"Ошибка: {str(e)}"

    def get_filename_from_url(self, url, index):
        """Генерация имени файла из URL или создание стандартного имени"""
        parsed = urlparse(url)
        path = parsed.path  
        
        if path and '.' in os.path.basename(path):
            filename = os.path.basename(path)
        else:
            filename = f"image_{index}.jpg"
        return filename

    def validate_download_path(self, path):
        """Проверка валидности пути для сохранения файлов"""
        try:
            path_obj = Path(path)
            
            if path_obj.exists():  
                if not path_obj.is_dir(): 
                    return False, "Указанный путь не является директорией"
                if not os.access(path, os.W_OK): 
                    return False, "Нет прав на запись в указанную директорию"
            else:
                try:
                    path_obj.mkdir(parents=True, exist_ok=True)  
                    
                    test_file = path_obj / ".write_test"
                    test_file.touch()  
                    test_file.unlink() 
                    
                except (OSError, PermissionError):
                    return False, "Невозможно создать директорию или нет прав на запись"

            return True, "Путь корректен"
            
        except Exception as e:
            return False, f"Ошибка валидации пути: {str(e)}"

    async def process_downloads(self, urls):
        """Обработка всех загрузок изображений асинхронно"""

        async with aiohttp.ClientSession() as session:
            tasks = []  

            for i, url in enumerate(urls):
                filename = self.get_filename_from_url(url, i + 1)
                task = self.download_image(session, url, filename)
                tasks.append(task)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, Exception):
                    self.download_results.append(("Ошибка", "unknown", f"Исключение: {str(result)}"))
                else:
                    status, url, info = result
                    self.download_results.append((status, url, info))

    def get_download_path(self):
        """Интерактивное получение и валидация пути для сохранения от пользователя"""
        while True: 
            path = input("Введите путь для сохранения изображений: ").strip()
            if not path:
                print("Путь не может быть пустым. Попробуйте снова.")
                continue 

            is_valid, message = self.validate_download_path(path)
            if is_valid:
                self.download_path = path
                break
            else:
                print(f"Некорректный путь: {message}")
                print("Пожалуйста, введите другой путь.")

    def get_image_urls(self):
        """Интерактивное получение списка URL от пользователя"""
        urls = []  

        while True:
            try:
                url = input().strip()
            except (EOFError, KeyboardInterrupt):
                print("\nПрерывание ввода.")
                break 

            if not url:  
                break  

            urls.append(url)  

        return urls 

    def print_summary(self):
        """Вывод итоговой сводки в виде форматированной таблицы"""

        print("+" + "-"*78 + "+")  
        print("| {:<60} | {:<10} |".format("Ссылка", "Статус"))
        print("+" + "-"*78 + "+")  

        for status, url, info in self.download_results:
            display_url = url if len(url) <= 60 else url[:57] + "..."
            print("| {:<60} | {:<10} |".format(display_url, status))

        print("+" + "-"*78 + "+")  
        successful = sum(1 for status, _, _ in self.download_results if status == "Успех")
        failed = sum(1 for status, _, _ in self.download_results if status == "Ошибка")
        


async def main_async():
    """Основная асинхронная функция программы"""
    downloader = ImageDownloader()

    try:
        downloader.get_download_path()

        urls = downloader.get_image_urls()

        if not urls:  
            print("Не введено ни одной ссылки. Программа завершена.")
            return  

        await downloader.process_downloads(urls)

        downloader.print_summary()

    except KeyboardInterrupt:
        print("\n\nПрограмма прервана пользователем.")
        if downloader.download_results:  
            print("Выводю текущую сводку...")
            downloader.print_summary()  
    except Exception as e:
        print(f"\nКритическая ошибка: {e}")
        if downloader.download_results:  
            print("Выводю текущую сводку...")
            downloader.print_summary() 


def main():
    """Главная функция - точка входа в программу"""
    try:
        asyncio.run(main_async())
    except RuntimeError as e:
        if "running event loop" in str(e):
            print("Обнаружена запущенная среда, используем альтернативный запуск...")
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import nest_asyncio
                nest_asyncio.apply()  
                loop.run_until_complete(main_async())
            else:
                loop.run_until_complete(main_async())
        else:
            raise e


if __name__ == "__main__":
    main()  