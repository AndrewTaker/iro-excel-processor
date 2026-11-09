<script lang="ts">
    let { children } = $props();
</script>

<nav class="navbar">
    <div class="nav-content">
        <a href="/workbooks" class="nav-brand">Обрабока xlsx файлов</a>
        <div class="nav-links">
            <a href="/workbooks">Файлы</a>
            <a href="/rules">Правила</a>
        </div>
    </div>
</nav>

<main>
    {@render children()}
</main>

<style>
    :global(body) {
        margin: 0;
        padding: 0;
        background-color: #f8f9fa;
        font-family: system-ui, -apple-system, sans-serif;
    }

    .navbar {
        background-color: #1f2937; /* Dark slate */
        padding: 1rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }

    .nav-content {
        max-width: 900px;
        margin: 0 auto;
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0 1rem;
    }

    .nav-brand {
        font-size: 1.25rem;
        font-weight: bold;
        color: #ffffff;
        text-decoration: none;
        letter-spacing: 0.5px;
    }

    .nav-links a {
        color: #d1d5db;
        text-decoration: none;
        margin-left: 1.5rem;
        font-weight: 500;
        transition: color 0.2s;
    }

    .nav-links a:hover {
        color: #ffffff;
    }

    main {
        padding-top: 1rem; 
    }
</style>
