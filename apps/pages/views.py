from django.shortcuts import render


def about(request):
    return render(request, 'pages/about.html')


def how_it_works(request):
    return render(request, 'pages/how_it_works.html')


def for_owners(request):
    return render(request, 'pages/for_owners.html')


def contacts(request):
    return render(request, 'pages/contacts.html')


def faq(request):
    return render(request, 'pages/faq.html')
