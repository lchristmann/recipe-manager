<?php

test('guests are redirected from the start page to the login page', function () {
    $response = $this->get('/');

    $response->assertRedirect('/login');
});