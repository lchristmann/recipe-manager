{{-- Public-demo language switch (only rendered when DEMO_MODE=true). Reuses Laravel's locale + lang/de.json. --}}
@if (config('demo.enabled'))
    @php
        $flags = ['de' => '🇩🇪', 'en' => '🇬🇧'];
    @endphp

    <div {{ $attributes->class('flex items-center gap-1 rounded-lg bg-zinc-200/60 p-1 dark:bg-zinc-800') }}
         role="group" aria-label="{{ __('Language') }}">
        @foreach (config('demo.locales') as $code => $label)
            <a href="{{ route('demo.language', $code) }}"
               hreflang="{{ $code }}" lang="{{ $code }}"
               @if (app()->getLocale() === $code) aria-current="true" @endif
               @class([
                   'flex flex-1 items-center justify-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm font-medium transition',
                   'bg-white text-zinc-900 shadow-sm dark:bg-zinc-600 dark:text-white' => app()->getLocale() === $code,
                   'text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-white' => app()->getLocale() !== $code,
               ])>
                <span aria-hidden="true">{{ $flags[$code] ?? '' }}</span>{{ $label }}
            </a>
        @endforeach
    </div>
@endif
